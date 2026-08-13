"""对话 API"""

import json
import os
import time
from fastapi import APIRouter
from agent.main_agent.MainAgent import MainAgent
from models.schema import ChatRequest, ChatResponse, MemoryCommitRequest
from utils.logger_tool import get_logger

router = APIRouter(prefix="/api", tags=["GIS AI 对话服务"])
log = get_logger(__name__)

# ──────────────────────────────────────────────────────────────
# 长期记忆「三保险」提交守卫
#   1) 显式：前端调 POST /api/chat/commit
#   2) 新会话触发：当前请求的 session_id 与上一次不同 → 提交上一个
#   3) 超时触发：某会话距上次活动超过阈值（默认 30 分钟）无新消息 → 提交
# 说明：以下为进程内模块级状态，单进程部署足够；多 worker 部署需改为
#       共享存储（如 Redis）以跨进程生效。
# ──────────────────────────────────────────────────────────────
_MEMORY_COMMIT_TIMEOUT_SECONDS = float(os.getenv("MEMORY_COMMIT_TIMEOUT_MINUTES", "30")) * 60
_session_activity: dict[str, tuple[float, str]] = {}  # session_id -> (last_activity_ts, user_id)
_last_session_id: str = "default"


def get_main_agent():
    return MainAgent()


async def _maybe_commit_session(main_agent: MainAgent, session_id: str, user_id: str) -> int:
    """提交单个会话到长期记忆；无历史或失败均静默处理，返回提交条数。"""
    try:
        count = await main_agent.commit_session_memory(session_id, user_id)
        if count:
            log.info(f"[Memory Guard] 已自动提交会话 {session_id} 共 {count} 条消息")
        return count
    except Exception as e:
        log.warning(f"[Memory Guard] 提交会话 {session_id} 失败: {e}")
        return 0


async def guard_commit_on_new_request(main_agent: MainAgent, session_id: str, user_id: str) -> None:
    """在每次对话请求进入时调用：兜底提交「已结束」的会话（新会话 + 超时两重保险）。"""
    global _last_session_id
    now = time.time()

    # 保险 3：超时触发——所有活跃会话中，距上次活动超过阈值的（非当前）一律提交
    for sid, (ts, uid) in list(_session_activity.items()):
        if sid != session_id and now - ts > _MEMORY_COMMIT_TIMEOUT_SECONDS:
            await _maybe_commit_session(main_agent, sid, uid)
            _session_activity.pop(sid, None)

    # 保险 2：新会话触发——当前 session 与上一次不同，提交上一个会话
    if _last_session_id and _last_session_id != session_id and _last_session_id in _session_activity:
        _ts, _uid = _session_activity[_last_session_id]
        await _maybe_commit_session(main_agent, _last_session_id, _uid)
        _session_activity.pop(_last_session_id, None)

    # 刷新当前会话活动时间（用户回来继续同一 session 时重新开始计时）
    _session_activity[session_id] = (now, user_id)
    _last_session_id = session_id


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """对话接口"""
    main_agent = get_main_agent()
    # 三保险：进入对话前先兜底提交已结束的会话（新会话 / 超时）
    await guard_commit_on_new_request(main_agent, request.session_id, request.user_id)
    try:
        log.info(f"[Chat] user_id={request.user_id}, query={request.query}")

        full_response = ""
        async for chunk in main_agent.get_stream(
            query=request.query,
            session_id=request.session_id,
            user_id=request.user_id,
        ):
            full_response += chunk

        return ChatResponse(
            code=200,
            message="success",
            data={
                "content": full_response,
                "session_id": request.session_id,
            },
        )

    except Exception as e:
        import traceback
        log.error(f"[Chat] 异常: {str(e)}\n{traceback.format_exc()}")
        return ChatResponse(
            code=500,
            message=str(e),
            data={"content": "", "error": str(e)},
        )


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """流式对话接口（SSE）"""
    from fastapi.responses import StreamingResponse
    import asyncio

    main_agent = get_main_agent()
    # 三保险：进入对话前先兜底提交已结束的会话（新会话 / 超时）
    await guard_commit_on_new_request(main_agent, request.session_id, request.user_id)

    async def event_generator():
        try:
            async for chunk in main_agent.get_stream(
                query=request.query,
                session_id=request.session_id,
                user_id=request.user_id,
            ):
                data = json.dumps({
                    "code": 200,
                    "data": {"content": chunk, "done": False},
                }, ensure_ascii=False)
                yield f"data: {data}\n\n"
                await asyncio.sleep(0.01)

            done_data = json.dumps({
                "code": 200,
                "data": {"content": "", "done": True, "session_id": request.session_id},
            }, ensure_ascii=False)
            yield f"data: {done_data}\n\n"
        except Exception as e:
            log.error(f"[Chat Stream] 异常: {str(e)}")
            error_data = json.dumps({
                "code": 500,
                "data": {"error": str(e), "done": True},
            }, ensure_ascii=False)
            yield f"data: {error_data}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
            "Access-Control-Allow-Origin": "*",
        },
    )


@router.post("/chat/commit")
async def commit_memory(request: MemoryCommitRequest):
    """对话结束时提交：把整段会话全量写入长期记忆（抽取 + 去重 + 持久化）。

    前端应在用户「结束对话 / 关闭窗口」时调用本接口；进行中的对话不调用，
    避免把半成品或用户改口前的错误事实写入长期记忆。
    """
    main_agent = get_main_agent()
    try:
        count = await _maybe_commit_session(main_agent, request.session_id, request.user_id)
        # 显式提交后从活动表移除，避免后续超时/新会话重复提交同一段
        _session_activity.pop(request.session_id, None)
        return ChatResponse(code=200, message="success", data={"committed": count})
    except Exception as e:
        log.error(f"[Chat Commit] 异常: {str(e)}")
        return ChatResponse(code=500, message=str(e), data={"committed": 0})
