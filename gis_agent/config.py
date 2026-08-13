"""配置管理模块"""

import os
import platform
import subprocess
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

_PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(_PROJECT_ROOT / ".env")


def _is_wsl() -> bool:
    """检测当前是否运行在 WSL 中"""
    try:
        return 'microsoft' in platform.uname().release.lower()
    except Exception:
        return False


def _detect_windows_gateway_ip() -> str | None:
    """在 WSL 中自动探测 Windows 宿主机的网关 IP"""
    if not _is_wsl():
        return None
    try:
        # 优先从默认路由获取网关 IP
        result = subprocess.run(
            ["ip", "route", "show", "default"],
            capture_output=True, text=True, timeout=2
        )
        if result.returncode == 0 and result.stdout:
            # 例: "default via 172.27.80.1 dev eth0"
            for line in result.stdout.splitlines():
                if "default" in line and "via" in line:
                    parts = line.split()
                    idx = parts.index("via") + 1
                    if idx < len(parts):
                        return parts[idx]
    except Exception:
        pass
    return None


def _resolve_gis_api_base(default: str) -> str:
    """解析 GIS API 基址
    - 若用户在 .env 显式指定完整 URL，直接用
    - 若在 WSL 且配置为 localhost，自动替换成网关 IP（避免 WSL→Windows localhost 转发失效）
    """
    env_val = os.getenv("GIS_API_BASE")
    if env_val and not env_val.startswith("http://localhost"):
        return env_val  # 用户显式指定了非 localhost 地址，原样使用

    base = env_val or default
    gw = _detect_windows_gateway_ip()
    if gw and "localhost" in base:
        return base.replace("localhost", gw)
    return base


class Settings(BaseSettings):
    """应用配置"""

    # 应用基本配置
    app_name: str = "GIS AI Agent Service"
    app_version: str = "1.0.0"
    debug: bool = False

    # 服务器配置
    host: str = "0.0.0.0"
    port: int = 8001

    # CORS配置
    cors_origins: str = "http://localhost:8080,http://localhost:5173"

    # LLM配置
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4"

    # 通义千问配置（优先使用）
    # 阿里云百炼用户：base_url 请使用控制台给出的专属兼容模式 endpoint，
    # 例如 https://ws-xxx.cn-beijing.maas.aliyuncs.com/compatible-mode/v1
    qwen_api_key: str = ""
    qwen_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    qwen_model: str = "qwen3.7-plus"
    qwen_embedding_model: str = "text-embedding-v3"

    # 智谱 GLM 配置（用于安全护栏等独立链路；cognee 知识图谱另有 cognee.yaml 配置）
    # 护栏刻意用与主链路（Qwen）不同的模型家族，构成模型多样性防御。
    zhipu_api_key: str = ""
    zhipu_base_url: str = "https://open.bigmodel.cn/api/paas/v4"

    # 安全护栏（图的输入前置节点）配置
    guardrail_enabled: bool = True
    # 智谱免费档，快且零成本；走常规 paas 端点（勿用 coding 端点，避免吃套餐额度）
    guardrail_model: str = "glm-4-flash"
    guardrail_base_url: str = "https://open.bigmodel.cn/api/paas/v4"
    guardrail_check_relevance: bool = True    # 是否做领域相关性检测（关掉省一次调用、降延迟）
    guardrail_block_irrelevant: bool = False  # 相关性不通过时是否拦截（默认仅记录）

    # mem0 长期语义记忆层配置
    mem0_enabled: bool = True
    mem0_collection: str = "gis_agent_memories"
    # Chroma 持久化路径（相对项目根；与 RAG 的 chroma 隔离，避免 collection 混淆）
    mem0_store_path: str = "data/mem0_store"



    # GIS Java 后端配置（WSL 中会自动替换为网关 IP）
    gis_api_base: str = _resolve_gis_api_base("http://localhost:8080")

    # 监控埋点：写入 Docker 容器 monitor-pg 的 agent_call_log 表（由 RisingWave CDC 同步）
    # 监控库独立于业务库：业务库在 Windows(5432)，监控库在 Docker(monitor-pg, 映射 5433)
    monitor_pg_url: str = "postgresql://postgres:123@localhost:5433/gis_db"
    monitor_enabled: bool = True

    # Redis配置
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 2
    redis_password: str = ""

    # 日志配置
    log_level: str = "INFO"

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"

    def get_cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(',')]


settings = Settings()


def get_settings() -> Settings:
    return settings
