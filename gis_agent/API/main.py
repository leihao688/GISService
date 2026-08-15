"""FastAPI 入口 —— 生命周期管理 + Skill 预加载"""

import asyncio
import os
import socket
import subprocess
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from config import settings

from agent.skills.skill_initializer import initialize_skills
from utils.logger_tool import get_logger

from API.chat import router as chat_router
from API.health import router as health_router

log = get_logger(__name__)

# 项目根目录（main.py 位于 API/ 下，上溯一级即为项目根）
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
# 优先使用项目自带 WSL venv 解释器，保证子进程依赖一致
_VENV_PY = _PROJECT_ROOT / ".venv_wsl" / "bin" / "python"
_PYTHON = str(_VENV_PY) if _VENV_PY.exists() else sys.executable

# 需要在 lifespan 拉起的本地 MCP 服务（名称, 脚本, 端口）
_MCP_TARGETS = [
    ("MCP Server", "start_mcp.py", 9000),
    ("Mem0 MCP Server", "start_mem0_mcp.py", 9001),
]

# 记录本进程拉起的 MCP 子进程 pid，便于 shutdown 复用 / 清理
_MCP_PID_FILE = _PROJECT_ROOT / "logs" / ".mcp_pids"


def _port_in_use(port: int) -> bool:
    """检测本地端口是否已被占用（避免重复拉起 MCP Server）。"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(("127.0.0.1", port)) == 0


def _read_saved_pids() -> dict:
    """读取上次记录的 MCP pid（port -> pid），用于 reload 期间复用存活实例。"""
    pids = {}
    try:
        if _MCP_PID_FILE.exists():
            for line in _MCP_PID_FILE.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line:
                    continue
                port_s, pid_s = line.split("=", 1)
                pids[int(port_s)] = int(pid_s)
    except Exception:
        pass
    return pids


def _pid_alive(pid: int) -> bool:
    """检测指定 pid 是否仍在运行。"""
    if pid <= 0:
        return False
    try:
        import os
        os.kill(pid, 0)  # 0 信号仅做存在性检查
        return True
    except OSError:
        return False


def _save_pids(procs):
    """把本次拉起的 (port, pid) 写入 pid 文件，供后续 reload / shutdown 参考。"""
    try:
        lines = [f"{port}={p.pid}" for p, _ in procs]
        _MCP_PID_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except Exception:
        pass


def _wait_for_mcp_ready(port: int, timeout: float = 15.0, interval: float = 0.5) -> bool:
    """轮询等待 MCP Server 的 HTTP 端点真正可响应（而非仅端口占用）。

    使用同步 httpx 探测，避免 asyncio + 子进程信号互相干扰。
    返回 True 表示端点已就绪。
    """
    try:
        import httpx
    except ImportError:
        # 没有 httpx 时退化为纯端口等待
        deadline = asyncio.get_event_loop().time() + timeout
        while asyncio.get_event_loop().time() < deadline:
            if _port_in_use(port):
                return True
            asyncio.sleep(interval)
        return _port_in_use(port)

    url = f"http://127.0.0.1:{port}/mcp"
    deadline = asyncio.get_event_loop().time() + timeout
    while asyncio.get_event_loop().time() < deadline:
        try:
            # 不抛出，仅看是否能建立连接并返回（streamable-http 端点会响应 4xx/2xx）
            with httpx.Client(timeout=interval) as client:
                resp = client.post(url, json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
                # 任何 HTTP 响应（含 4xx）都说明服务已起
                return True
        except Exception:
            pass
        await asyncio.sleep(interval)
    return _port_in_use(port)


def _start_mcp_subprocesses():
    """在应用启动时以子进程拉起 MCP Server 与 Mem0 MCP Server，
    使 `python -m API.main` 一处启动即拉齐本地工具服务（不含 Neo4j / Docker 栈）。
    若端口已被占用（服务已在跑）则跳过，避免冲突。返回进程列表供 shutdown 回收。
    """
    log_dir = _PROJECT_ROOT / "logs"
    log_dir.mkdir(exist_ok=True)

    targets = _MCP_TARGETS
    procs = []
    # 复制当前环境变量，保证子进程能找到 PATH / venv 等
    child_env = os.environ.copy()
    # 读取上次记录的 pid，reload 期间若旧实例仍存活则直接复用（不杀、不重拉）
    saved_pids = _read_saved_pids()
    for name, script, port in targets:
        if _port_in_use(port):
            old_pid = saved_pids.get(port)
            if old_pid and _pid_alive(old_pid):
                log.info(f"[Lifespan] 端口 {port} 已被占用且旧 {name} (pid={old_pid}) 存活，直接复用，跳过拉起")
            else:
                log.info(f"[Lifespan] 端口 {port} 已被占用，{name} 视为已在运行，跳过拉起")
            continue
        log_path = log_dir / f"{Path(script).stem}.log"
        try:
            # stdout/stderr 必须传文件对象或 fd，不能是字符串路径
            log_file = open(log_path, "a", encoding="utf-8", buffering=1)
            popen_kwargs = dict(
                cwd=str(_PROJECT_ROOT),
                stdout=log_file,
                stderr=subprocess.STDOUT,
                env=child_env,
            )
            # 彻底脱离 reloader 进程组：新建会话，避免 uvicorn reload 重启 worker
            # 时发给进程组的信号波及 MCP 子进程（导致刚拉起就被 SIGTERM 关闭）
            if os.name == "posix":
                popen_kwargs["start_new_session"] = True
            p = subprocess.Popen([_PYTHON, script], **popen_kwargs)
            procs.append((p, log_file))
            log.info(f"[Lifespan] 已拉起 {name} (pid={p.pid}, 日志={log_path.name})")
        except Exception as e:
            log.warning(f"[Lifespan] 拉起 {name} 失败: {e}")
    # 记录本次新拉起的 pid（供后续 reload 复用；旧实例未加入 procs，不会被杀）
    if procs:
        _save_pids(procs)
    return procs


def _stop_mcp_subprocesses(procs):
    """应用关闭时回收本进程拉起的子进程（优雅终止）。

    策略：uvicorn reload 模式下 worker 会频繁重启，若每次 shutdown 都杀掉 MCP，
    新 worker 起来时端口尚在释放、探测超时，会导致 Skill 工具加载失败（0 工具）。
    因此这里【不主动杀 MCP】，仅关闭日志文件句柄；MCP 进程因 start_new_session
    已脱离进程组，会在 reload 周期持续存活，由 pid 文件复用。
    完全退出（Ctrl+C 终止 reloader）时由操作系统回收；残留实例下次启动自动复用。
    如需强制清理所有 MCP，调用 _cleanup_all_mcp()。
    """
    for p, log_file in procs:
        try:
            if log_file is not None:
                log_file.close()
        except Exception:
            pass


def _cleanup_all_mcp():
    """强制清理所有由本项目管理拉起的 MCP 子进程（端口 + pid 文件）。

    用于需要彻底关闭 MCP 的场景（如部署停止、排障）。手动执行：
        python -c "from API.main import _cleanup_all_mcp; _cleanup_all_mcp()"
    """
    saved = _read_saved_pids()
    for port, pid in saved.items():
        if _pid_alive(pid):
            try:
                os.kill(pid, 15)  # SIGTERM
                log.info(f"[MCP] 已终止 {port} 对应进程 pid={pid}")
            except Exception as e:
                log.warning(f"[MCP] 终止 pid={pid} 失败: {e}")
    # 兜底：按脚本名清理
    for name, script, port in _MCP_TARGETS:
        try:
            if os.name == "posix":
                subprocess.run(["pkill", "-f", script], check=False)
        except Exception:
            pass
    try:
        if _MCP_PID_FILE.exists():
            _MCP_PID_FILE.unlink()
    except Exception:
        pass


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期 —— 拉起 MCP 子服务 + 预加载 Skills/MCP 工具"""
    log.info(f"🚀 {settings.app_name} v{settings.app_version} 启动中...")
    log.info(f"   LLM: {__import__('os').environ.get('LLM_MODEL_ID', 'qwen-plus')}")
    log.info(f"   GIS 后端: {settings.gis_api_base}")

    # 拉起 MCP / Mem0 MCP 子进程；逐个等待其 HTTP 端点真正就绪后再加载 Skill 工具
    mcp_procs = _start_mcp_subprocesses()
    for name, script, port in _MCP_TARGETS:
        ok = await _wait_for_mcp_ready(port)
        log.info(f"[Lifespan] {name} (:{port}) 就绪探测: {'OK' if ok else '超时（将继续尝试加载）'}")

    # 🔥 预加载 Skill（注册 + 加载 MCP 工具）
    try:
        await initialize_skills()
        log.info("[Lifespan] Skills 初始化完成")
    except Exception as e:
        log.warning(f"[Lifespan] Skills 初始化部分失败: {e}")

    yield

    _stop_mcp_subprocesses(mcp_procs)
    log.info("👋 应用关闭")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_cors_origins_list(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router)
app.include_router(health_router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("API.main:app", host=settings.host, port=settings.port, reload=True)
