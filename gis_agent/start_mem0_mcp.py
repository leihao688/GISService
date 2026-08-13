"""
启动 Mem0 长期记忆 MCP Server —— 将 mem0 记忆操作暴露为 MCP 协议
独立进程运行，Agent 通过 MCP 客户端连接（与 start_mcp.py 的 GIS Server 平级）

默认监听 streamable-http://0.0.0.0:9001/mcp
可用环境变量覆盖：MEM0_MCP_HOST / MEM0_MCP_PORT / MEM0_MCP_PATH
"""
import sys
sys.path.insert(0, '.')

from agent.memory.mem0_mcp_server import mcp

mcp.run(
    transport="streamable-http",
    host="0.0.0.0",
    port=9001,
    path="/mcp",
)
