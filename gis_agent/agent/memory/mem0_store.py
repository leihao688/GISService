"""长期语义记忆层 —— 基于 mem0（Memory 类）

职责：
- retrieve(user_id, query): 从长期记忆中检索与当前问题相关的「关于用户 / 历史偏好 /
  已确认事实」的事实片段，格式化为可注入 system prompt 的上下文块。
- add(user_id, messages): 一轮对话结束后，把 (user, assistant) 交给 mem0 抽取并持久化
  事实，实现跨会话的长期记忆。

与现有 SessionMemory（短期窗口历史）互补：
- SessionMemory 管「最近聊了啥」（最近 20 条原始对话）；
- 本模块管「用户是谁、有哪些稳定偏好与已确认事实」（经抽取/去重的语义事实）。

存储：向量库复用 Chroma（与 RAG 隔离的独立 collection），LLM / Embedder 走项目统一的 Qwen。
所有阻塞调用（mem0 的 search / add 会访问 LLM 与向量库）均经 asyncio.to_thread 异步化，
避免阻塞事件循环；任一环节失败仅告警、不影响主回答。
"""

import asyncio
import os
from typing import List, Optional

from utils.logger_tool import get_logger
from config import settings
from utils.config_load import rag_config
from dotenv import load_dotenv
load_dotenv()
log = get_logger(__name__)


def _build_mem0_config() -> dict:
    """构造 mem0 配置：LLM + Embedder 与主对话（create_chat_model）完全统一，从 rag.yaml 读取。

    之前这里残留了智谱 GLM 的硬编码（ZHIPU_API_KEY / glm-5.2 / embedding-3），
    导致 mem0 用智谱 key 打 OpenAI 基础地址而 404。现在全部从 rag_config 读取，
    与 factor.py 的 create_chat_model 用同一套 key / base_url / 模型名。
    """

    api_key = rag_config.get("dashscope_api_key")
    base_url = rag_config.get("dashscope_base_url", "https://dashscope.aliyuncs.com/compatible-mode/v1")
    chat_model = rag_config.get("chat_model_name", "qwen3.7-plus-2026-05-26")
    embed_model = rag_config.get("embedding_model_name", "qwen3.7-text-embedding")
    embed_dims = int(rag_config.get("mem0_embedding_dims", 1024))
    store_path = getattr(settings, "mem0_store_path", "data/mem0_store")
    # store_path 相对项目根解析
    if not os.path.isabs(store_path):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        store_path = os.path.join(root, store_path)
    os.makedirs(store_path, exist_ok=True)

    return {
        "version": "v1.1",
        "llm": {
            "provider": "openai",
            "config": {
                "model": chat_model,
                "temperature": 0.1,
                "max_tokens": 2000,
                "openai_base_url": base_url,
                "api_key": api_key,
            },
        },
        "embedder": {
            "provider": "openai",
            "config": {
                "model": embed_model,
                "openai_base_url": base_url,
                "api_key": api_key,
                "embedding_dims": embed_dims,
            },
        },
        "vector_store": {
            "provider": "chroma",
            "config": {
                "collection_name": getattr(settings, "mem0_collection", "gis_agent_memories"),
                "path": store_path,
            },
        },
    }


class Mem0Store:
    """mem0 长期记忆封装（懒加载单例语义，由 MainAgent 持有）"""

    def __init__(self):
        self._available = False
        self._memory = None
        try:
            if not getattr(settings, "mem0_enabled", True):
                log.info("[Mem0] 已通过配置关闭，跳过初始化")
                return
            api_key = rag_config.get("dashscope_api_key")
            if not api_key:
                log.warning("[Mem0] 缺少 API Key（rag.yaml dashscope_api_key），无法初始化，已降级为不启用")
                return
            # mem0 的 OpenAI 客户端仍可能读取 OPENAI_API_KEY 环境变量，做安全兜底（不覆盖已有值）
            os.environ.setdefault("OPENAI_API_KEY", api_key)
            from mem0 import Memory
            cfg = _build_mem0_config()
            try:
                self._memory = Memory.from_config(cfg)
            except TypeError:
                # 不同版本兼容：部分版本接受位置参数 config
                self._memory = Memory(cfg)
            self._available = True
            log.info("[Mem0] 长期记忆层初始化成功（Chroma collection="
                     f"{cfg['vector_store']['config']['collection_name']}）")
        except ImportError:
            log.warning("[Mem0] 未安装 mem0ai（pip install mem0ai），长期记忆未启用")
        except Exception as e:
            log.warning(f"[Mem0] 初始化失败，已降级为不启用: {e}")

    @property
    def available(self) -> bool:
        return self._available

    async def retrieve(self, user_id: str, query: str, limit: int = 5) -> str:
        """检索与 query 相关的长期记忆，返回可注入 prompt 的文本块；无可用记忆返回空串。"""
        if not self._available:
            return ""
        try:
            res = await asyncio.to_thread(
                self._memory.search, query, filters={"user_id": user_id}, limit=limit
            )
            mems = res.get("results", []) if isinstance(res, dict) else []
            lines = []
            for m in mems:
                text = m.get("memory") or m.get("text") or ""
                if text:
                    lines.append(f"- {text}")
            if not lines:
                return ""
            return (
                "【用户长期记忆（来自历史会话的已抽取事实，仅作背景参考；"
                "不得将其当作本次查询的权威土壤数据，权威数据须以工具返回为准）】\n"
                + "\n".join(lines)
            )
        except Exception as e:
            log.warning(f"[Mem0] 检索失败: {e}")
            return ""

    async def add(self, user_id: str, messages: List[dict]) -> None:
        """把一轮 (user, assistant) 交给 mem0 抽取并持久化长期事实。失败仅告警。"""
        if not self._available:
            return
        if not messages:
            return
        try:
            await asyncio.to_thread(self._memory.add, messages, user_id=user_id)
        except Exception as e:
            log.warning(f"[Mem0] 写入失败: {e}")


# 模块级单例（延迟到首次访问时由调用方自行实例化亦可；此处提供便捷获取）
_store_singleton: Optional[Mem0Store] = None


def get_mem0_store() -> Mem0Store:
    global _store_singleton
    if _store_singleton is None:
        _store_singleton = Mem0Store()
    return _store_singleton
