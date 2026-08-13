"""
Skill 加载器 - 从 Markdown 文件（SKILL.md）加载角色定义

设计目标：
- 让 Skill（角色）的定义从 Python 代码迁移到 Markdown，非程序员也能改 prompt/工具/触发词。
- 每个 SKILL.md 形如：

    ---
    name: data
    description: 土壤数据专家
    triggers:
      - 查询
      - 地块
    tools:
      - query_soil
      - get_overview
    priority: 15
    examples:
      - 查询红壤分布情况
    ---

    你是一个专业的土壤数据专家。
    ...（正文即 system prompt）...

字段说明：
- tools: 工具名列表；特殊值 "*" 表示加载全部 MCP 工具（用于 chat 兜底）。
- prompt_file: 可选，若设置则 prompt 从该 yaml 配置键对应的文件读取（正文被忽略），便于复用已有 prompt 文件。
- triggers/priority/examples 缺省即为空/0/[]。

加载时按工具名解析为真实工具对象；工具未加载则跳过并告警，不崩溃。
"""
import os
from typing import List, Dict

import yaml
from langchain_core.tools import BaseTool

from agent.skills.skill_registry import Skill
from agent.skills.actions import ACTION_BUILDERS
from utils.prompt_load import load_prompt
from utils.logger_tool import get_logger

log = get_logger(__name__)

# SKILL.md 存放目录（与本文件同级的 defs/）
SKILL_DIR = os.path.join(os.path.dirname(__file__), "defs")


def _split_frontmatter(text: str):
    """分离 YAML frontmatter 与正文。返回 (frontmatter: dict, body: str)。"""
    if not text.startswith("---"):
        return {}, text.strip()
    lines = text.split("\n")
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return {}, text.strip()
    fm_text = "\n".join(lines[1:end])
    body = "\n".join(lines[end + 1:]).strip()
    try:
        fm = yaml.safe_load(fm_text) or {}
    except yaml.YAMLError as e:
        log.warning(f"[SkillLoader] frontmatter 解析失败: {e}")
        fm = {}
    if not isinstance(fm, dict):
        fm = {}
    return fm, body


def load_skills(skill_dir: str, tool_map: Dict[str, BaseTool]) -> List[Skill]:
    """从目录下所有 *.md 加载 Skill 对象。tool_map: 名称 -> 真实工具对象。"""
    skills: List[Skill] = []
    if not os.path.isdir(skill_dir):
        log.warning(f"[SkillLoader] 技能目录不存在: {skill_dir}")
        return skills

    for fname in sorted(os.listdir(skill_dir)):
        if not fname.endswith(".md"):
            continue
        path = os.path.join(skill_dir, fname)
        try:
            with open(path, "r", encoding="utf-8") as f:
                raw = f.read()
        except Exception as e:
            log.warning(f"[SkillLoader] 读取 {fname} 失败: {e}")
            continue

        fm, body = _split_frontmatter(raw)
        name = fm.get("name") or fname[:-3]
        triggers = fm.get("triggers") or []
        priority = fm.get("priority", 0)
        description = fm.get("description", "")
        examples = fm.get("examples") or []

        # 工具解析
        tool_spec = fm.get("tools")
        if tool_spec == "*" or tool_spec is None:
            resolved_tools = list(tool_map.values())
        elif isinstance(tool_spec, list):
            resolved_tools = [t for n in tool_spec if (t := tool_map.get(n))]
            missing = [n for n in tool_spec if n not in tool_map]
            if missing:
                log.warning(f"[SkillLoader] 技能 '{name}' 以下工具未加载，已跳过: {missing}")
        else:
            resolved_tools = []

        # 内置动作（确定性能力包）：解析为 Skill 专属工具并挂载
        # 这是 skill 区别于纯 prompt 的关键——把确定性流程/规则固化成代码提供给 Agent
        actions_spec = fm.get("actions") or []
        action_tools = []
        if isinstance(actions_spec, list):
            for act in actions_spec:
                builder = ACTION_BUILDERS.get(act)
                if builder is None:
                    log.warning(f"[SkillLoader] 技能 '{name}' 引用了未知动作: {act}")
                    continue
                try:
                    tool = builder(tool_map)
                    action_tools.append(tool)
                except Exception as e:
                    log.warning(f"[SkillLoader] 构建动作 '{act}' 失败: {e}")
        resolved_tools = resolved_tools + action_tools

        # prompt 解析（优先 prompt_file，否则用正文）
        prompt_file = fm.get("prompt_file")
        if prompt_file:
            try:
                prompt = load_prompt(prompt_file)
            except Exception as e:
                log.warning(f"[SkillLoader] 技能 '{name}' 加载 prompt_file 失败，回退正文: {e}")
                prompt = body
        else:
            prompt = body

        if not prompt:
            log.warning(f"[SkillLoader] 技能 '{name}' 未提供 prompt，将使用空 prompt")

        skill = Skill(
            name=name,
            triggers=triggers,
            prompt=prompt,
            tools=resolved_tools,
            description=description,
            priority=priority,
            examples=examples,
            actions=action_tools,
        )
        skills.append(skill)
        log.info(f"[SkillLoader] 已加载技能: {name} (工具数={len(resolved_tools)}, 动作数={len(action_tools)})")

    return skills
