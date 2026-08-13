"""
多Agent系统中的子Agent定义 + Supervisor 路由逻辑

设计原则：
- 子 Agent（worker）不再各自硬编码 prompt 与工具，而是**从 skill_registry 读取对应角色的
  Skill（Single Source of Truth）**：prompt 与 tools 与单 Agent 模式共用同一份定义。
- 当前收敛为 3 个专家 worker + Supervisor 编排：
    data      —— 土壤数据专家（查询/统计/酸化/对比）
    knowledge —— 土壤学知识专家（RAG+KG 融合检索）
    spatial   —— 空间分析专家（适宜性/缓冲/叠加，带地图副作用）
  + Supervisor（调度主管，负责路由与汇总）

- 若某角色在 skill_registry 中缺失或未配置工具，则回退为通用兜底 prompt + 全部 MCP 工具，保证不崩。
"""

import json
from typing import List, Literal
from pydantic import BaseModel, Field
from langchain.agents import create_agent
from langchain_core.tools import BaseTool
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import Runnable

from agent.multi_agent.state import MultiAgentState
from agent.skills.skill_registry import skill_registry
from agent.tools.middleware import monitor_tool_call, log_before_model
from models.factor import create_chat_model
from utils.logger_tool import get_logger

log = get_logger(__name__)

# ========== Agent 标签常量（与 skill_registry 中的角色名一致） ==========
DATA = "data"
KNOWLEDGE = "knowledge"
SPATIAL = "spatial"
GENERAL = "general"   # 通用闲聊 / 兜底回复节点（无工具，直接用 LLM 作答）
FINISH = "FINISH"

ALL_AGENTS = [DATA, KNOWLEDGE, SPATIAL]

# 通用节点的系统提示词：可自然闲聊，也能对专业问题作引导，不编造数据
GENERAL_SYSTEM_PROMPT = """你是「土壤AI助手」，一个友好、专业、可闲聊的 AI 助手。
- 对于土壤相关的查询、统计、知识、空间分析问题，按用户需求自然作答；
- 对于问候、寒暄、闲聊等非专业问题，自然、简洁地回应即可，不要生硬地只罗列功能；
- 若用户的问题明显需要调用数据/工具才能回答，请自然地提示可通过专业 Agent 帮他查询，但不要编造任何数据或结论。
请用与用户相同的语言回答。"""

# 角色缺失时的兜底 prompt（正常情况不会用到，skill 注册后才走）
_FALLBACK_PROMPT = "你是一个专业的数字土壤分析助手，请基于工具返回的真实数据回答用户问题。"


# ========== 子Agent工厂 ==========

def _build_agent(
    name: str,
    system_prompt: str,
    tools: List[BaseTool],
) -> Runnable:
    """创建并缓存一个 LangChain Agent"""
    return create_agent(
        model=create_chat_model(),
        tools=tools,
        system_prompt=system_prompt,
        middleware=[monitor_tool_call, log_before_model],
    )


class SubAgentFactory:
    """子Agent工厂 —— 延迟创建 + 缓存；角色定义来自 skill_registry"""

    def __init__(self, mcp_tools: List[BaseTool]):
        self._tools = {t.name: t for t in mcp_tools}
        self._agents = {}

    def get_agent(self, role: str) -> Runnable:
        """根据角色名获取子 Agent。prompt 与 tools 统一从 skill_registry 读取。"""
        if role not in self._agents:
            skill = skill_registry.get_skill(role)
            if skill and skill.tools:
                prompt, tools = skill.prompt, skill.tools
            else:
                log.warning(
                    f"[SubAgentFactory] 角色 '{role}' 未配置 Skill 或 tools 为空，回退为通用兜底"
                )
                prompt = _FALLBACK_PROMPT
                tools = list(self._tools.values())
            self._agents[role] = _build_agent(role, prompt, tools)
            log.info(f"[SubAgentFactory] 已构建 Agent: {role} (工具数={len(tools)})")
        return self._agents[role]


# ========== 答案审核（纠错） ==========
# Verifier 严格只依据「worker 本次调用产生的工具真实输出」核对回答，
# 不靠模型自身知识补事实，避免「两个 LLM 互相盖章」式的橡皮图章审核。
ROLE_LABEL = {
    DATA: "土壤数据专家",
    KNOWLEDGE: "土壤学知识专家",
    SPATIAL: "空间分析专家",
}
VERIFY_ROLES = {DATA, KNOWLEDGE, SPATIAL}  # 对这些角色启用基于工具输出的纠错
MAX_REVISIONS = 1  # 最多修订轮数，避免无限循环与额外延迟

VERIFIER_SYSTEM_PROMPT = """你是一名严格的答案审核员。你的任务是检查【待审核回答】是否与【工具真实输出】一致。

### 审核原则（极其重要）
1. 你**只能依据**下方提供的【工具真实输出】进行判断，禁止用你自己的知识去"补充"或"纠正"事实。
2. 逐条核对回答中的所有**具体数值、实体名称、比例关系、结论**：
   - 若回答引用的数值与工具输出不一致 → 记为问题；
   - 若回答声称了工具输出中**根本不存在**的事实/数据 → 记为幻觉问题；
   - 若回答自相矛盾 → 记为问题。
3. 仅当回答完全可由工具输出支撑时，才判 pass=true。

### 角色
你是「{role}」的审核员。

### 输出
只返回 JSON，不要其他文字：
{{"pass": true 或 false, "issues": "若不过关，逐条列出问题（引用具体错误内容）；若过关留空字符串"}}
"""


async def verify_answer(answer_text: str, tool_texts: List[str], role: str) -> dict:
    """基于工具真实输出核对回答。返回 {"pass": bool, "issues": str}。"""
    if not tool_texts:
        return {"pass": True, "issues": ""}
    model = create_chat_model()
    evidence = "\n\n".join(str(t) for t in tool_texts)
    prompt = VERIFIER_SYSTEM_PROMPT.format(role=ROLE_LABEL.get(role, role))
    messages = [
        SystemMessage(content=prompt),
        HumanMessage(content=(
            f"【工具真实输出】\n{evidence}\n\n"
            f"【待审核回答】\n{answer_text}\n\n"
            f"请只返回 JSON：{{\"pass\": true/false, \"issues\": \"...\"}}"
        )),
    ]
    try:
        resp = await model.ainvoke(messages)
        raw = resp.content.strip()
        if "```" in raw:
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip()
        decision = json.loads(raw)
        return {
            "pass": bool(decision.get("pass", True)),
            "issues": decision.get("issues", ""),
        }
    except Exception as e:
        log.warning(f"[Verifier] 审核解析失败，放行: {e}")
        return {"pass": True, "issues": ""}


# ========== Supervisor 路由决策 ==========
#
# 采用「Pydantic 工具委派」模式，而非让 LLM 吐 JSON 再 json.loads：
# 每个委派目标定义为一个 Pydantic schema，其 docstring 即该工具的路由描述；
# LLM bind_tools 后通过「调用哪个工具」来表达路由意图，
# 决策时直接读取 tool_calls[0].name 映射到目标 Agent。
# 类型安全、原生支持结构化参数传递，且无需 try/except + 关键词回退。

class ToDataAssistant(BaseModel):
    """转交给「土壤数据专家」处理。
    擅长：查询具体地块数据、按维度统计分析、酸化分析、多地区对比。
    适用场景：『海淀区有哪些地块』『pH低于5.0的红壤』『各土壤类型占比』
    『比较A区和B区的有机质』『哪些地区酸化严重』。"""
    request: str = Field(description="转交给土壤数据专家处理的用户请求")


class ToKnowledgeAssistant(BaseModel):
    """转交给「土壤学知识专家」处理。
    擅长：专业知识问答、概念解释、改良建议（基于 RAG + 知识图谱融合检索）。
    适用场景：『什么是土壤酸化』『如何改良酸性土壤』『有机质有什么作用』。"""
    request: str = Field(description="转交给知识专家处理的用户请求")


class ToSpatialAssistant(BaseModel):
    """转交给「空间分析专家」处理。
    擅长：调用真实 GIS 接口进行空间计算（适宜性评价、缓冲区、叠加），
    并产出供前端绘图的 [MAP_ACTION] 标记。
    适用场景：『茶树适宜性评价』『帮我评价哪里适合种茶』『缓冲区分析』
    『某坐标附近有哪些地块』『多边形叠加分析』。"""
    request: str = Field(description="转交给空间分析专家处理的用户请求")


class FinishConversation(BaseModel):
    """结束本轮编排。当用户的请求已得到充分回答、或当前为无需专业工具的闲聊/寒暄时调用。"""
    reason: str = Field(default="", description="结束编排的简短理由")


# 委派工具（Pydantic schema）→ 内部 Agent 标签
SUPERVISOR_TOOLS = [ToDataAssistant, ToKnowledgeAssistant, ToSpatialAssistant, FinishConversation]
_TOOL_TO_AGENT = {
    "ToDataAssistant": DATA,
    "ToKnowledgeAssistant": KNOWLEDGE,
    "ToSpatialAssistant": SPATIAL,
    "FinishConversation": FINISH,
}

SUPERVISOR_SYSTEM_PROMPT = """你是 GIS 土壤分析系统的调度主管。请根据用户请求与已有对话，选择**一个**最合适的动作（工具）：

- 需要查询数据 / 统计 / 酸化 / 对比 → 转交 data 专家；
- 纯知识类问题（概念、原理、措施）→ 转交 knowledge 专家；
- 含『适宜性 / 缓冲 / 叠加 / 附近地块 / 空间分析』等空间分析 → 转交 spatial 专家；
- 若涉及多个领域（如『对比京沪土壤并解释酸化差异』），分步处理：本轮先转交最相关的专家，后续轮次再转交另一位；
- 当问题已得到充分回答、或为无需工具的闲聊/寒暄 → 调用结束工具。

一次只调用一个工具。请严格依据工具描述选择最匹配的专家，不要凭空编造任何数据或结论。"""


async def supervisor_decision(state: MultiAgentState) -> dict:
    """Supervisor 节点：LLM 通过「工具调用」表达路由意图，类型安全、无需 JSON 解析与关键词回退。

    契约不变：返回 ``{"next": <agent|FINISH>}``，由 supervisor_graph 的条件边消费。
    """
    model = create_chat_model().bind_tools(SUPERVISOR_TOOLS)

    messages = [SystemMessage(content=SUPERVISOR_SYSTEM_PROMPT)]
    messages.extend(state["messages"])
    messages.append(HumanMessage(content="请根据以上对话，选择一个动作：转交给最合适的专家，或结束编排。"))

    response = await model.ainvoke(messages)

    # 直接读取工具调用名 → 路由目标；模型未发工具调用则视为结束
    # （图会在全程尚无 AI 回答时转 GENERAL 生成自然回复，否则落到 END）
    tool_calls = getattr(response, "tool_calls", None) or []
    if tool_calls:
        call = tool_calls[0]
        name = call["name"] if isinstance(call, dict) else getattr(call, "name", "")
        next_agent = _TOOL_TO_AGENT.get(name, FINISH)
        args = call.get("args", {}) if isinstance(call, dict) else getattr(call, "args", {})
        detail = str(args.get("reason") or args.get("request") or "")
    else:
        name, detail, next_agent = "", "no-tool-call", FINISH

    log.info(f"[Supervisor] → {next_agent} | 工具={name or '无'} | 详情={detail[:80]}")
    return {"next": next_agent}
