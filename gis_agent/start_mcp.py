"""
启动本地 MCP Server —— 将 GIS 工具暴露为 MCP 协议
独立进程运行，Agent 通过 MCP 客户端连接
"""
import sys
sys.path.insert(0, '.')

from agent.tools.gis_tools import mcp

print("=" * 50)
print("🌱 GIS 土壤分析 MCP Server")
print("=" * 50)

# 启动 MCP HTTP 服务器
mcp.run(
    transport="streamable-http",
    host="0.0.0.0",
    port=9000,
    path="/mcp",
)
