"""mem0 长期记忆 MCP Server —— 基于 FastMCP 将 mem0 操作暴露为 MCP 工具。

设计原则：
- 复用 agent.memory.mem0_store._build_mem0_config() 构造配置（LLM / Embedder 走 Qwen，
  向量库走独立 Chroma collection），与项目内「直接调用 mem0」的 Mem0Store 完全一致，
  不重复造轮子（mem0 本身的逻辑全部交给 from mem0 import Memory，我们只做协议封装）。
- 提供一个独立进程运行的 MCP Server，与 gis_tools.py（GIS 工具）平级，
  Agent 通过 langchain-mcp-adapters 以 streamable-http 连接，拿到记忆类工具。

暴露工具：
- add_memory(user_id, messages)        : 抽取并持久化一轮对话的长期语义事实
- search_memory(user_id, query, limit) : 检索与 query 相关的用户长期记忆
- get_all_memories(user_id)            : 获取某用户的全部长期记忆
- delete_memory(memory_id, user_id)    : 按 memory_id 删除一条记忆
- delete_all_memories(user_id)         : 删除某用户的全部记忆

启动：python start_mem0_mcp.py （默认 streamable-http :9001/mcp，可用环境变量覆盖）
"""

import asyncio
import os
from typing import List, Optional

from fastmcp import FastMCP

from utils.logger_tool import get_logger
from config import settings
from agent.memory.mem0_store import _build_mem0_config

log = get_logger(__name__)

mcp = FastMCP(name="mem0_memory_service")

# 进程内 mem0.Memory 单例（首次调用时惰性创建）
_memory_instance = None


def _get_memory():
    """惰性创建并返回进程内唯一的 mem0.Memory 实例。"""
    global _memory_instance
    if _memory_instance is None:
        if not getattr(settings, "mem0_enabled", True):
            raise RuntimeError("[Mem0 MCP] mem0 已通过配置关闭 (mem0_enabled=False)")
        if not settings.qwen_api_key:
            raise RuntimeError("[Mem0 MCP] 缺少 qwen_api_key，无法初始化 mem0")
        # mem0 的 OpenAI 客户端仍可能读取 OPENAI_API_KEY，做安全兜底
        os.environ.setdefault("OPENAI_API_KEY", settings.qwen_api_key)
        from mem0 import Memory
        cfg = _build_mem0_config()
        try:
            _memory_instance = Memory.from_config(cfg)
        except TypeError:
            _memory_instance = Memory(cfg)
        log.info("[Mem0 MCP] Memory 实例初始化成功")
    return _memory_instance


def _format(results) -> str:
    """把 mem0 返回的 results 列表规整为可读文本。"""
    if not results:
        return "（无记忆）"
    lines = []
    for m in results:
        text = m.get("memory") or m.get("text") or m.get("data") or ""
        mid = m.get("id") or ""
        if text:
            lines.append(f"- {text}" + (f"  [id={mid}]" if mid else ""))
    return "\n".join(lines) if lines else "（无记忆）"


@mcp.tool(
    description="将一轮对话 (messages: 含 role=user/assistant 与 content 的消息列表) "
                "交给 mem0 抽取并持久化为该用户的长期语义记忆。"
)
async def add_memory(user_id: str, messages: List[dict]) -> str:
    if not messages:
        return "（messages 为空，未写入）"
    try:
        await asyncio.to_thread(_get_memory().add, messages, user_id=user_id)
        return f"已为 user_id={user_id} 写入 {len(messages)} 条消息到长期记忆"
    except Exception as e:
        log.warning(f"[Mem0 MCP] add_memory 失败: {e}")
        return f"写入失败: {e}"


@mcp.tool(
    description="检索与 query 相关的用户长期记忆，返回相关事实文本列表。"
)
async def search_memory(user_id: str, query: str, limit: int = 5) -> str:
    try:
        res = await asyncio.to_thread(
            _get_memory().search, query, filters={"user_id": user_id}, limit=limit
        )
        results = res.get("results", []) if isinstance(res, dict) else []
        return _format(results)
    except Exception as e:
        log.warning(f"[Mem0 MCP] search_memory 失败: {e}")
        return f"检索失败: {e}"


@mcp.tool(
    description="获取某用户的全部长期记忆（去重后的语义事实）。"
)
async def get_all_memories(user_id: str) -> str:
    try:
        res = await asyncio.to_thread(_get_memory().get_all, user_id=user_id)
        results = res.get("results", []) if isinstance(res, dict) else []
        return _format(results)
    except Exception as e:
        log.warning(f"[Mem0 MCP] get_all_memories 失败: {e}")
        return f"获取失败: {e}"


@mcp.tool(
    description="按 memory_id 删除一条记忆（可选携带 user_id 作过滤）。"
)
async def delete_memory(memory_id: str, user_id: Optional[str] = None) -> str:
    try:
        if user_id:
            await asyncio.to_thread(_get_memory().delete, memory_id, user_id=user_id)
        else:
            await asyncio.to_thread(_get_memory().delete, memory_id)
        return f"已删除记忆 id={memory_id}"
    except Exception as e:
        log.warning(f"[Mem0 MCP] delete_memory 失败: {e}")
        return f"删除失败: {e}"


@mcp.tool(
    description="删除某用户的全部长期记忆。"
)
async def delete_all_memories(user_id: str) -> str:
    try:
        await asyncio.to_thread(_get_memory().delete_all, user_id=user_id)
        return f"已删除 user_id={user_id} 的全部记忆"
    except Exception as e:
        log.warning(f"[Mem0 MCP] delete_all_memories 失败: {e}")
        return f"删除失败: {e}"


if __name__ == "__main__":
    # 允许通过环境变量覆盖监听地址（与 start_mcp.py 保持一致风格）
    host = os.getenv("MEM0_MCP_HOST", "0.0.0.0")
    port = int(os.getenv("MEM0_MCP_PORT", "9001"))
    path = os.getenv("MEM0_MCP_PATH", "/mcp")
    print("=" * 50)
    print("🧠 Mem0 长期记忆 MCP Server")
    print(f"   {host}:{port}{path}")
    print("=" * 50)
    mcp.run(transport="streamable-http", host=host, port=port, path=path)
