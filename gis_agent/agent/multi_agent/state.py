"""
多Agent协作状态定义
"""

from typing import TypedDict, Annotated, List
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class MultiAgentState(TypedDict):
    """多Agent协作的共享状态"""
    messages: Annotated[List[BaseMessage], add_messages]
    next: str  # supervisor 决定下一步调用哪个 agent（或 FINISH）
    context: dict  # 跨 Agent 共享的上下文数据
    # 安全护栏是否拦截了本次输入（True 时条件边短路到 END，不进 supervisor）
    guardrail_blocked: bool
