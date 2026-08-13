"""
MCP 工具管理器 - 单例模式
支持多服务器、懒加载、远程魔搭 MCP 服务
"""
import os
import sys
import asyncio
import traceback
from pathlib import Path
from typing import List, Dict
from langchain_core.tools import BaseTool
from dotenv import load_dotenv

# 从项目根目录加载 .env（而非当前工作目录）
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
load_dotenv(_PROJECT_ROOT / ".env")

from utils.logger_tool import get_logger

log = get_logger(__name__)

# 本地 MCP 服务（如果有的话）
LOCAL_MCP_URL = os.getenv("MCP_SERVER_URL", "")
# Mem0 长期记忆 MCP 服务（独立进程，start_mem0_mcp.py）
MEM0_MCP_URL = os.getenv("MEM0_MCP_URL", "")

# 从环境变量读取远程 MCP 配置
BING_MCP_URL = os.getenv("BING_MCP_URL", "")
BING_MCP_API_KEY = os.getenv("BING_MCP_API_KEY", "")
FETCH_MCP_URL = os.getenv("FETCH_MCP_URL", "")
FETCH_MCP_API_KEY = os.getenv("FETCH_MCP_API_KEY", "")
IMAGE_GEN_MCP_URL = os.getenv("IMAGE_GEN_MCP_URL", "")
IMAGE_GEN_MCP_API_KEY = os.getenv("IMAGE_GEN_MCP_API_KEY", "")


class MCPToolManager:
    """MCP 工具管理器 - 单例模式"""

    _instance = None
    _tools = None
    _loading_lock = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._loading_lock = asyncio.Lock()
        return cls._instance

    async def get_tools(self) -> List[BaseTool]:
        """获取 MCP 工具列表（懒加载）"""
        async with self._loading_lock:
            if self._tools is None:
                self._tools = await self._load_tools()
            return self._tools

    @staticmethod
    async def _load_tools() -> List[BaseTool]:
        """从多个 MCP Server 加载工具"""
        try:
            from langchain_mcp_adapters.client import MultiServerMCPClient
        except ImportError:
            log.warning("[MCPToolManager] langchain_mcp_adapters 未安装，跳过 MCP 工具加载")
            return []

        try:
            servers: Dict[str, dict] = {}

            # 1. 本地 MCP 服务
            if LOCAL_MCP_URL:
                servers["local_gis"] = {
                    "transport": "streamable_http",
                    "url": LOCAL_MCP_URL,
                }
                log.info(f"[MCPToolManager] 已配置本地 MCP: {LOCAL_MCP_URL}")
            else:
                log.warning(f"[MCPToolManager] ⚠️ 未检测到 MCP_SERVER_URL 环境变量！请检查 .env 文件")

            # 1b. Mem0 长期记忆服务
            if MEM0_MCP_URL:
                servers["local_mem0"] = {
                    "transport": "streamable_http",
                    "url": MEM0_MCP_URL,
                }
                log.info(f"[MCPToolManager] 已配置 Mem0 MCP: {MEM0_MCP_URL}")
            else:
                log.info("[MCPToolManager] 未检测到 MEM0_MCP_URL，跳过 Mem0 记忆服务")

            # 2. 必应搜索
            if BING_MCP_URL:
                config = {"transport": "streamable_http", "url": BING_MCP_URL}
                if BING_MCP_API_KEY:
                    config["headers"] = {"Authorization": f"Bearer {BING_MCP_API_KEY}"}
                servers["bing_search"] = config

            # 3. Fetch 网页抓取
            if FETCH_MCP_URL:
                config = {"transport": "streamable_http", "url": FETCH_MCP_URL}
                if FETCH_MCP_API_KEY:
                    config["headers"] = {"Authorization": f"Bearer {FETCH_MCP_API_KEY}"}
                servers["fetch"] = config

            # 4. 图像生成
            if IMAGE_GEN_MCP_URL:
                config = {"transport": "streamable_http", "url": IMAGE_GEN_MCP_URL}
                if IMAGE_GEN_MCP_API_KEY:
                    config["headers"] = {"Authorization": f"Bearer {IMAGE_GEN_MCP_API_KEY}"}
                servers["image_gen"] = config

            if not servers:
                log.info("[MCPToolManager] 未配置任何 MCP 服务器，返回空工具列表")
                return []

            client = MultiServerMCPClient(servers)

            try:
                raw_tools = await client.get_tools()
                log.info(f"[MCPToolManager] 成功加载 {len(raw_tools)} 个 MCP 工具")
                return raw_tools
            except Exception as e:
                log.warning(f"[MCPToolManager] 批量加载失败: {str(e)[:100]}")
                # 逐个尝试
                all_tools = []
                for name, config in servers.items():
                    try:
                        single = MultiServerMCPClient({name: config})
                        tools = await single.get_tools()
                        all_tools.extend(tools)
                        log.info(f"[MCPToolManager] {name}: {len(tools)} 个工具")
                    except Exception as se:
                        log.warning(f"[MCPToolManager] {name} 加载失败: {str(se)[:50]}")
                log.info(f"[MCPToolManager] 共成功加载 {len(all_tools)} 个 MCP 工具")
                return all_tools

        except Exception as e:
            log.error(f"[MCPToolManager] 加载失败: {traceback.format_exc()}")
            return []


# 全局单例
mcp_tool_manager = MCPToolManager()
