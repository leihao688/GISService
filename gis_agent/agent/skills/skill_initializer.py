"""
Skill 初始化器 - 应用启动时注册所有 Skill（角色定义的唯一数据源）

设计原则：
- Skill 是「角色」的单一数据源，既被单 Agent 模式（skill 路由）使用，
  也被多 Agent 模式（sub_agents 从 skill_registry 读取 prompt/tools 实例化 worker）复用。
- 角色的 prompt / 工具 / 触发词 / 优先级现在**全部定义在 Markdown 文件**
  （agent/skills/defs/*.md，frontmatter + 正文），由 loader 解析为 Skill 对象。
  改角色定义只需编辑对应 .md，无需动 Python 代码，单/多两套模式同步生效。
- 当前收敛为 3 个专家角色 + 1 个兜底：
    data      —— 土壤数据专家：查询 / 统计 / 酸化 / 对比
    knowledge —— 土壤学知识专家：RAG + 知识图谱融合检索
    spatial   —— 空间分析专家：适宜性 / 缓冲区 / 叠加（带地图副作用）
    chat      —— 兜底通用助手（持有全部工具）
"""
import asyncio

from agent.tools.mcp_client import mcp_tool_manager
from agent.skills.skill_registry import skill_registry
from agent.skills.loader import load_skills, SKILL_DIR
from utils.logger_tool import get_logger

log = get_logger(__name__)


async def initialize_skills():
    """加载 MCP 工具，并从 agent/skills/defs/*.md 解析注册所有 Skill"""
    log.info("[SkillInitializer] 开始加载 Skills...")

    # 加载 MCP 工具（可能为空）
    all_mcp_tools = await mcp_tool_manager.get_tools()
    log.info(f"[SkillInitializer] 已加载 {len(all_mcp_tools)} 个 MCP 工具")

    # 工具名 -> 工具对象
    tool_map = {tool.name: tool for tool in all_mcp_tools}

    # 从 Markdown 文件加载并注册所有 Skill（工具未加载时自动跳过，避免崩溃）
    skills = load_skills(SKILL_DIR, tool_map)
    for skill in skills:
        skill_registry.register(skill)

    log.info(f"[SkillInitializer] 成功注册 {len(skill_registry.get_all_skills())} 个 Skills")
    for name, skill in skill_registry.get_all_skills().items():
        log.info(f"  - {name}: {skill.description} (优先级={skill.priority})")


if __name__ == "__main__":
    asyncio.run(initialize_skills())
