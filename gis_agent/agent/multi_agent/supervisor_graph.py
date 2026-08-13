"""
Supervisor 多Agent协作图

流程：
  START → guardrail_check → [supervisor | END(拦截)] → supervisor → [data | knowledge | spatial] → ... → END

角色定义（prompt/tools）来自 skill_registry，与单 Agent 模式的 Skill 共用同一份数据源。
"""

from typing import List, Optional

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.tools import BaseTool
from langchain_core.messages import AIMessage, ToolMessage, HumanMessage, SystemMessage

from agent.multi_agent.state import MultiAgentState
from agent.multi_agent.sub_agents import (
    SubAgentFactory,
    supervisor_decision,
    DATA, KNOWLEDGE, SPATIAL, GENERAL, FINISH, ALL_AGENTS,
    verify_answer, VERIFY_ROLES, MAX_REVISIONS, GENERAL_SYSTEM_PROMPT,
)
from agent.guardrails.guardrail import guardrail_check, route_after_guardrail
from models.factor import create_chat_model
from agent.tools.middleware import monitor_tool_call, log_before_model, current_agent_name
from utils.logger_tool import get_logger

log = get_logger(__name__)


def _last_ai(messages) -> Optional[AIMessage]:
    """取消息列表中最后一条 AIMessage（排除 ToolMessage）"""
    for m in reversed(messages):
        if isinstance(m, AIMessage) and not isinstance(m, ToolMessage):
            return m
    return None


class SupervisorGraph:
    """Supervisor 多Agent协作图 —— 单例"""

    def __init__(self, mcp_tools: List[BaseTool]):
        self.factory = SubAgentFactory(mcp_tools)
        self.graph = self._build_graph()
        log.info("[SupervisorGraph] 多Agent协作图已构建")

    # ========== Agent 节点函数 ==========

    async def _run_agent(self, state: MultiAgentState, agent_name: str) -> dict:
        """通用子Agent执行节点（角色定义从 skill_registry 读取），内含基于工具输出的纠错"""
        agent = self.factory.get_agent(agent_name)

        # 设置当前 agent 名到 context var，供 middleware 工具埋点读取
        token = current_agent_name.set(agent_name)

        try:
            log.info(f"[{agent_name}] 开始执行...")
            conv = list(state["messages"])
            try:
                result = await agent.ainvoke({"messages": conv})
            except Exception as e:
                log.error(f"[{agent_name}] 执行失败: {e}")
                return {
                    "messages": [AIMessage(content=f"[{agent_name}] 执行异常: {str(e)}")],
                }

            new_messages = result.get("messages", [])
            conv.extend(new_messages)
            answer = _last_ai(new_messages)

            # 纠错：以 worker 本次产生的工具真实输出为依据，核对回答一致性与幻觉
            if agent_name in VERIFY_ROLES and answer is not None:
                tool_texts = [m.content for m in new_messages if isinstance(m, ToolMessage)]
                for _ in range(MAX_REVISIONS):
                    verdict = await verify_answer(str(answer.content), tool_texts, agent_name)
                    if verdict.get("pass"):
                        break
                    log.info(f"[{agent_name}] 审核未通过，进入修订：{str(verdict.get('issues', ''))[:120]}")
                    conv.append(HumanMessage(
                        content="审核发现回答与工具真实输出不一致，请严格依据工具数据修正"
                                "（不要编造、不要保留错误数值）：\n" + str(verdict.get("issues", ""))
                    ))
                    try:
                        result = await agent.ainvoke({"messages": conv})
                    except Exception as e:
                        log.error(f"[{agent_name}] 修订失败: {e}")
                        break
                    new_messages = result.get("messages", [])
                    conv.extend(new_messages)
                    answer = _last_ai(new_messages)
                    for m in new_messages:
                        if isinstance(m, ToolMessage):
                            tool_texts.append(m.content)

            if answer is not None:
                log.info(f"[{agent_name}] 完成，输出长度={len(str(answer.content))}")
                return {"messages": [answer]}
            else:
                return {"messages": [AIMessage(content=f"[{agent_name}] 未产生有效输出")]}
        finally:
            current_agent_name.reset(token)

    async def _data_node(self, state: MultiAgentState) -> dict:
        return await self._run_agent(state, DATA)

    async def _knowledge_node(self, state: MultiAgentState) -> dict:
        return await self._run_agent(state, KNOWLEDGE)

    async def _spatial_node(self, state: MultiAgentState) -> dict:
        return await self._run_agent(state, SPATIAL)

    async def _general_node(self, state: MultiAgentState) -> dict:
        """通用闲聊 / 兜底节点：无工具，直接用 LLM 基于上下文自然作答。
        仅在 Supervisor 判定 FINISH 且全程尚无任何 AI 回答时进入，避免闲聊/寒暄
        被错误路由到专业 Agent，也避免直接落到写死的问候语兜底。"""
        model = create_chat_model()
        conv = list(state["messages"])
        if not conv or not isinstance(conv[0], SystemMessage):
            conv = [SystemMessage(content=GENERAL_SYSTEM_PROMPT)] + conv
        try:
            resp = await model.ainvoke(conv)
            return {"messages": [AIMessage(content=resp.content)]}
        except Exception as e:
            log.error(f"[general] 生成回复失败: {e}")
            return {"messages": [AIMessage(content=f"生成回复失败：{str(e)}")]}

    # ========== 路由函数 ==========

    @staticmethod
    def _route_next(state: MultiAgentState) -> str:
        """根据 supervisor 决策路由到对应 agent 或结束"""
        next_agent = state.get("next", FINISH)
        if next_agent == FINISH:
            # 若全程尚未产生任何 AI 回答（如闲聊/寒暄被误判 FINISH），
            # 转交通用节点生成自然语言回复；已有回答才真正结束。
            msgs = state.get("messages", [])
            has_ai = any(
                isinstance(m, AIMessage) and not isinstance(m, ToolMessage)
                for m in msgs
            )
            if not has_ai:
                return GENERAL
            return END
        if next_agent in ALL_AGENTS:
            return next_agent
        return END

    # ========== 构建图 ==========

    def _build_graph(self) -> StateGraph:
        builder = StateGraph(MultiAgentState)

        # 添加节点
        builder.add_node("supervisor", supervisor_decision)
        builder.add_node(DATA, self._data_node)
        builder.add_node(KNOWLEDGE, self._knowledge_node)
        builder.add_node(SPATIAL, self._spatial_node)
        builder.add_node(GENERAL, self._general_node)

        # Supervisor 路由
        builder.add_conditional_edges(
            "supervisor",
            self._route_next,
            {
                DATA: DATA,
                KNOWLEDGE: KNOWLEDGE,
                SPATIAL: SPATIAL,
                GENERAL: GENERAL,
                END: END,
            },
        )

        # 每个子Agent执行完 → 回到 supervisor 继续决策
        for agent_name in ALL_AGENTS:
            builder.add_edge(agent_name, "supervisor")
        # 通用节点作答后回到 supervisor；此时已有 AI 回答，supervisor 会 FINISH → END
        builder.add_edge(GENERAL, "supervisor")

        # 安全护栏前置节点：START → guardrail_check →（supervisor | END）
        # 越狱输入被拦下时直接短路到 END，不进入 supervisor、不消耗主链路 Qwen 调用
        builder.add_node("guardrail_check", guardrail_check)
        builder.add_edge(START, "guardrail_check")
        builder.add_conditional_edges(
            "guardrail_check",
            route_after_guardrail,
            {"supervisor": "supervisor", END: END},
        )

        # 使用内存 checkpointer 支持多轮
        memory = MemorySaver()
        return builder.compile(checkpointer=memory)
