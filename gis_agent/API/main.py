"""FastAPI 入口 —— 生命周期管理 + Skill 预加载"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from config import settings

from agent.skills.skill_initializer import initialize_skills
from utils.logger_tool import get_logger

from API.chat import router as chat_router
from API.health import router as health_router

log = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期 —— 启动时预加载 Skills 和 MCP 工具"""
    log.info(f"🚀 {settings.app_name} v{settings.app_version} 启动中...")
    log.info(f"   LLM: {__import__('os').environ.get('LLM_MODEL_ID', 'qwen-plus')}")
    log.info(f"   GIS 后端: {settings.gis_api_base}")

    # 🔥 预加载 Skill（注册 + 加载 MCP 工具）
    try:
        await initialize_skills()
        log.info("[Lifespan] Skills 初始化完成")
    except Exception as e:
        log.warning(f"[Lifespan] Skills 初始化部分失败: {e}")

    yield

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
