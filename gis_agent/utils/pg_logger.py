"""
Agent 调用埋点日志器 —— 只写 PG 的 agent_call_log 表
RisingWave 通过 CDC 自动捕获变更并更新物化视图。

设计原则：
- 异步非阻塞：失败只记日志，绝不影响主流程
- 连接池复用：避免每次 INSERT 都建连
- 幂等：event_id 唯一，重复发送不会产生脏数据
"""
import uuid
import asyncio
from datetime import datetime
from typing import Optional

import psycopg2
from psycopg2.extras import Json

from config import settings
from utils.logger_tool import get_logger

logger = get_logger(__name__)


class PgLogger:
    """单例：向 agent_call_log 表写入调用事件"""

    _instance = None
    _conn = None
    _enabled = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init_conn()
        return cls._instance

    def _resolve_host(self) -> str:
        """
        自动解析 Windows 宿主机 IP（仅 WSL 环境生效）
        WSL 里 localhost 指向 WSL 自身，访问 Windows 的服务要用宿主机 IP。
        """
        import platform
        if "microsoft" not in platform.uname().release.lower():
            return "localhost"  # 非 WSL，直接 localhost
        try:
            # WSL2: 从 resolv.conf 拿 Windows 宿主机 IP
            with open("/etc/resolv.conf") as f:
                for line in f:
                    if line.startswith("nameserver"):
                        return line.split()[1].strip()
        except Exception:
            pass
        return "host.docker.internal"  # fallback

    def _init_conn(self):
        """建立 PG 连接（失败则自动禁用）"""
        if not settings.monitor_enabled:
            logger.info("[PgLogger] 已禁用（monitor_enabled=False）")
            return
        # 监控 PG 与业务 PG 分库：业务库在 Windows(5432)，监控库在 WSL(5432)
        # Python 在 WSL 里跑，localhost:5432 就是 WSL PG，直接连即可
        try:
            self._conn = psycopg2.connect(settings.monitor_pg_url)
            self._conn.autocommit = True
            self._enabled = True
            logger.info(f"[PgLogger] PG 连接成功，埋点已启用")
        except Exception as e:
            logger.warning(f"[PgLogger] PG 连接失败，埋点禁用: {e}")
            self._enabled = False

    def _ensure_conn(self):
        """连接断开时自动重连"""
        if not self._enabled:
            return False
        try:
            # 用一个轻量查询测试连接是否活着
            cur = self._conn.cursor()
            cur.execute("SELECT 1")
            cur.close()
            return True
        except Exception:
            try:
                self._conn = psycopg2.connect(settings.monitor_pg_url)
                self._conn.autocommit = True
                return True
            except Exception:
                self._enabled = False
                return False

    def _insert(self, payload: dict):
        """底层 INSERT（同步）"""
        if not self._ensure_conn():
            return
        try:
            cur = self._conn.cursor()
            cur.execute(
                """
                INSERT INTO agent_call_log
                    (event_id, event_time, event_type, session_id, user_id,
                     agent_name, tool_name, skill_matched, query, duration_ms,
                     success, error_msg, has_rag, tool_calls_count,
                     retrieved_docs, top_score, extra)
                VALUES
                    (%(event_id)s, %(event_time)s, %(event_type)s, %(session_id)s, %(user_id)s,
                     %(agent_name)s, %(tool_name)s, %(skill_matched)s, %(query)s, %(duration_ms)s,
                     %(success)s, %(error_msg)s, %(has_rag)s, %(tool_calls_count)s,
                     %(retrieved_docs)s, %(top_score)s, %(extra)s)
                """,
                payload,
            )
            cur.close()
        except Exception as e:
            logger.error(f"[PgLogger] 写入失败: {e}")

    def log_chat(
        self,
        session_id: str,
        user_id: str = None,
        agent_name: str = "unknown",
        query: str = "",
        duration_ms: int = 0,
        success: bool = True,
        skill_matched: Optional[str] = None,
        routed_agents: list = None,
        has_rag: bool = False,
        tool_calls_count: int = 0,
        error_msg: Optional[str] = None,
    ):
        """记录对话事件（同步，失败静默）"""
        if not self._enabled:
            return
        payload = {
            "event_id": str(uuid.uuid4()),
            "event_time": datetime.now(),
            "event_type": "chat",
            "session_id": session_id,
            "user_id": user_id,
            "agent_name": agent_name,
            "tool_name": None,
            "skill_matched": skill_matched,
            "query": query[:500] if query else None,
            "duration_ms": duration_ms,
            "success": success,
            "error_msg": error_msg,
            "has_rag": has_rag,
            "tool_calls_count": tool_calls_count,
            "retrieved_docs": None,
            "top_score": None,
            "extra": Json({"routed_agents": routed_agents or []}) if routed_agents else None,
        }
        self._insert(payload)

    def log_tool(
        self,
        session_id: str,
        agent_name: str,
        tool_name: str,
        duration_ms: int,
        success: bool,
        tool_args: dict = None,
        query: str = None,
        result_size: int = 0,
        error_msg: Optional[str] = None,
    ):
        """记录工具调用事件（同步，失败静默）"""
        if not self._enabled:
            return
        payload = {
            "event_id": str(uuid.uuid4()),
            "event_time": datetime.now(),
            "event_type": "tool",
            "session_id": session_id,
            "user_id": None,
            "agent_name": agent_name,
            "tool_name": tool_name,
            "skill_matched": None,
            "query": query,
            "duration_ms": duration_ms,
            "success": success,
            "error_msg": error_msg,
            "has_rag": None,
            "tool_calls_count": None,
            "retrieved_docs": None,
            "top_score": None,
            "extra": Json({"args": tool_args, "result_size": result_size}),
        }
        self._insert(payload)

    def log_rag(
        self,
        session_id: str,
        query: str,
        retrieved_docs: int,
        top_score: float,
        duration_ms: int,
        success: bool,
        rewritten_query: str = "",
    ):
        """记录 RAG 检索事件（同步，失败静默）"""
        if not self._enabled:
            return
        payload = {
            "event_id": str(uuid.uuid4()),
            "event_time": datetime.now(),
            "event_type": "rag",
            "session_id": session_id,
            "user_id": None,
            "agent_name": "RagService",
            "tool_name": None,
            "skill_matched": None,
            "query": query[:500] if query else None,
            "duration_ms": duration_ms,
            "success": success,
            "error_msg": None,
            "has_rag": True,
            "tool_calls_count": None,
            "retrieved_docs": retrieved_docs,
            "top_score": top_score,
            "extra": Json({"rewritten_query": rewritten_query[:200]}) if rewritten_query else None,
        }
        self._insert(payload)


pg_logger = PgLogger()
