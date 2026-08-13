"""工具调用中间件 —— 日志监控 + PG 埋点"""

import time
import contextvars
from typing import Callable

from langchain.agents.middleware import wrap_tool_call, before_model
from langchain.tools.tool_node import ToolCallRequest
from langchain_core.messages import ToolMessage
from langgraph.types import Command
from langchain.agents import AgentState
from langgraph.runtime import Runtime

from utils.logger_tool import get_logger
from utils.pg_logger import pg_logger

logger = get_logger(__name__)

current_agent_name = contextvars.ContextVar("current_agent_name", default="unknown")
current_session_id = contextvars.ContextVar("current_session_id", default=None)


@wrap_tool_call
async def monitor_tool_call(
    request: ToolCallRequest,
    handler: Callable[[ToolCallRequest], ToolMessage | Command],
) -> ToolMessage | Command:
    agent_name = current_agent_name.get()
    session_id = current_session_id.get()
    tool_name = request.tool_call["name"]
    tool_args = request.tool_call["args"]
    logger.info(f"[{agent_name}] 调用工具: {tool_name}, 参数: {tool_args}")

    start = time.time()
    success = True
    error_msg = None
    try:
        result = await handler(request)
        logger.info(f"[{agent_name}] 工具 {tool_name} 执行成功")
        return result
    except Exception as e:
        success = False
        error_msg = str(e)[:500]
        logger.error(f"[{agent_name}] 工具 {tool_name} 调用失败: {error_msg}")
        raise e
    finally:
        duration_ms = int((time.time() - start) * 1000)
        # PG 埋点（异步非阻塞，失败不影响主流程）
        try:
            pg_logger.log_tool(
                session_id=session_id,
                agent_name=agent_name,
                tool_name=tool_name,
                duration_ms=duration_ms,
                success=success,
                error_msg=error_msg,
                query=str(tool_args)[:500] if tool_args else None,
            )
        except Exception as log_err:
            logger.debug(f"埋点写入失败（已忽略）: {log_err}")


@before_model
def log_before_model(
    state: AgentState,
    runtime: Runtime,
):
    return None
