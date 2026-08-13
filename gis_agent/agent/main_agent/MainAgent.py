"""GIS 土壤分析主 Agent —— 支持单Agent(Skill路由) 和 多Agent协作(Supervisor)"""

import asyncio
import os
import time

from langchain.agents import create_agent
from langchain_core.messages import HumanMessage, AIMessage, AIMessageChunk, ToolMessage, SystemMessage

from agent.tools.mcp_client import mcp_tool_manager
from agent.tools.middleware import monitor_tool_call, log_before_model, current_agent_name, current_session_id
from agent.memory.SessionMemory import SessionMemory
from agent.memory.mem0_store import Mem0Store
from agent.skills.skill_initializer import skill_registry
from agent.skills.skill_intent import intent_classifier
from agent.multi_agent.supervisor_graph import SupervisorGraph
from models.factor import create_chat_model
from utils.logger_tool import get_logger
from utils.prompt_load import main_prompts_load
from utils.pg_logger import pg_logger


log = get_logger(__name__)

# 是否启用多Agent协作（可通过环境变量 USE_MULTI_AGENT=false 关闭）
USE_MULTI_AGENT = os.getenv("USE_MULTI_AGENT", "true").lower() in ("true", "1", "yes")


class MainAgent:
    def __init__(self):
        self.session_memory = SessionMemory()
        self.mem0 = Mem0Store()  # 长期语义记忆层（未安装/未配置时自动降级）
        self._supervisor_graph = None  # 延迟初始化

    # ========== 记忆辅助 ==========

    async def _memory_block(self, user_id: str, query: str) -> str:
        """检索与当前问题相关的长期记忆，返回可注入 prompt 的文本块（失败返回空串）。"""
        try:
            return await self.mem0.retrieve(user_id, query)
        except Exception as e:
            log.warning(f"[Mem0] 检索异常: {e}")
            return ""

    async def commit_session_memory(self, session_id: str, user_id: str = "default") -> int:
        """对话『结束』时调用：把整段会话全量提交为长期记忆（抽取 + 去重 + 持久化）。

        设计原则（参考 Claude Code）：
        - 进行中的对话只作为「工作记忆」全量注入上下文，不提前抽取为长期记忆；
        - 用户对同一话题中途改口 / 纠错时，半成品事实不会被错误写入；
        - 只有会话结束，才用完整 transcript 让 mem0 一次性抽取稳定事实。
        返回实际提交的消息条数（0 表示无内容）。
        """
        history = self.session_memory.get_history(session_id)
        if not history:
            return 0
        messages = [
            {"role": item["role"], "content": item["content"]}
            for item in history
            if item.get("role") in ("user", "assistant") and item.get("content")
        ]
        if not messages:
            return 0
        try:
            await self.mem0.add(user_id, messages)
            log.info(f"[MainAgent] 会话 {session_id} 已提交 {len(messages)} 条消息到长期记忆")
        except Exception as e:
            log.warning(f"[Mem0] 存储异常: {e}")
        return len(messages)

    # ========== 核心流式入口 ==========

    async def get_stream(self, query: str, session_id: str = "default", user_id: str = "default"):
        # 设置 session_id 到上下文，供 middleware 工具埋点读取
        session_token = current_session_id.set(session_id)
        start = time.time()
        success = True
        agent_mode = "MultiAgent" if USE_MULTI_AGENT else "SingleAgent"
        try:
            if USE_MULTI_AGENT:
                async for chunk in self._multi_agent_stream(query, session_id, user_id):
                    yield chunk
            else:
                async for chunk in self._single_agent_stream(query, session_id, user_id):
                    yield chunk
        except Exception as e:
            success = False
            # 异常时立即埋点
            self._log_chat(session_id, user_id, agent_mode, query, start, success)
            current_session_id.reset(session_token)
            raise
        else:
            # 正常结束埋点
            self._log_chat(session_id, user_id, agent_mode, query, start, success)
            current_session_id.reset(session_token)

    def _log_chat(self, session_id, user_id, agent_mode, query, start, success):
        """对话埋点（同步写入，失败不影响主流程）"""
        duration_ms = int((time.time() - start) * 1000)
        try:
            pg_logger.log_chat(
                session_id=session_id,
                user_id=user_id,
                agent_name=agent_mode,
                query=query,
                duration_ms=duration_ms,
                success=success,
            )
            log.info(f"[埋点] chat 事件已记录: session={session_id}, 耗时={duration_ms}ms")
        except Exception as log_err:
            log.warning(f"[埋点] chat 埋点失败: {log_err}")

    # ==================== 多Agent协作模式 ====================

    async def _multi_agent_stream(self, query: str, session_id: str = "default", user_id: str = "default"):
        token = current_agent_name.set("Supervisor")
        full_output = ""
        try:
            # 1. 加载 MCP 工具
            mcp_tools = await mcp_tool_manager.get_tools()
            log.info(f"[MultiAgent] 从 MCP 获取到 {len(mcp_tools)} 个工具")

            # 2. 延迟初始化 Supervisor 图
            if self._supervisor_graph is None:
                self._supervisor_graph = SupervisorGraph(mcp_tools)

            # 3. 加载历史
            history_data = self.session_memory.get_history(session_id)
            messages = []
            for item in history_data:
                if item["role"] == "user":
                    messages.append(HumanMessage(content=item["content"]))
                elif item["role"] == "assistant":
                    messages.append(AIMessage(content=item["content"]))
            messages.append(HumanMessage(content=query))

            # 3.5 注入长期记忆（作为 system 消息插入头部，supervisor 与所有 worker 均可见）
            mem_block = await self._memory_block(user_id, query)
            if mem_block:
                messages.insert(0, SystemMessage(content=mem_block))

            # 4. 构建图配置（用于多轮对话的记忆）
            config = {"configurable": {"thread_id": session_id}}

            # 5. 流式执行多Agent图
            log.info(f"[MultiAgent] 开始执行 Supervisor 流程")
            last_ai_content = ""

            async for chunk in self._supervisor_graph.graph.astream(
                {"messages": messages, "next": "", "context": {}},
                config,
                stream_mode="values",
            ):
                # 检查是否有新的 AI 消息
                msgs = chunk.get("messages", [])
                if msgs:
                    last_msg = msgs[-1]
                    if isinstance(last_msg, AIMessage) and last_msg.content:
                        if last_msg.content != last_ai_content:
                            new_content = last_msg.content[len(last_ai_content):] if last_ai_content else last_msg.content
                            if new_content.strip():
                                last_ai_content = last_msg.content
                                full_output += new_content
                                yield new_content

            # 如果流式没有捕获到输出，用 invoke 获取
            if not full_output.strip():
                result = await self._supervisor_graph.graph.ainvoke(
                    {"messages": messages, "next": "", "context": {}},
                    config,
                )
                for msg in reversed(result.get("messages", [])):
                    if isinstance(msg, AIMessage) and msg.content and msg.content.strip():
                        full_output = msg.content
                        yield msg.content
                        break

            # 仍然没有输出时，生成默认问候回复
            if not full_output.strip():
                fallback = "你好！我是土壤AI助手，可以帮你查询土壤数据、统计分析、了解土壤学知识。请问有什么可以帮助你的？"
                full_output = fallback
                yield fallback

            # 6. 保存会话（仅记录到工作记忆；长期记忆在会话结束时由 commit_session_memory 统一提交）
            self.session_memory.add_message(session_id, "user", query)
            if full_output.strip():
                self.session_memory.add_message(session_id, "assistant", full_output)

        except Exception as e:
            log.error(f"[MultiAgent] 异常: {e}", exc_info=True)
            fallback = f"多Agent协作异常：{str(e)}"
            full_output = full_output or fallback
            yield fallback
        finally:
            current_agent_name.reset(token)

    # ==================== 单Agent Skill路由模式（原有逻辑） ====================

    async def _single_agent_stream(self, query: str, session_id: str = "default", user_id: str = "default"):
        token = current_agent_name.set("MainAgent")
        try:
            # 1. 获取 MCP 工具
            mcp_tools = await mcp_tool_manager.get_tools()
            log.info(f"[MainAgent] 从 MCP 获取到 {len(mcp_tools)} 个工具")

            # 2. Skill 路由：智能匹配
            matched_skill = await skill_registry.smart_match_skill(query, intent_classifier)

            if matched_skill:
                log.info(f"[MainAgent] 匹配到 Skill: {matched_skill.name} (优先级={matched_skill.priority})")
                system_prompt = matched_skill.prompt
            else:
                log.info("[MainAgent] 未匹配特定 Skill，使用默认 Prompt")
                system_prompt = main_prompts_load()

            # 3. 工具列表：优先用匹配到的 Skill 绑定的专属工具（skill 级工具隔离）；
            #    若 Skill 未配置 tools（空列表），则回退为全部 MCP 工具，保证不遗漏。
            base_tools = (matched_skill.tools
                          if (matched_skill and matched_skill.tools)
                          else mcp_tools)
            seen = set()
            tools = []
            for t in base_tools:
                if t.name not in seen:
                    seen.add(t.name)
                    tools.append(t)

            # 4. 创建 Agent
            agent = create_agent(
                model=create_chat_model(),
                tools=tools,
                system_prompt=system_prompt,
                middleware=[monitor_tool_call, log_before_model],
            )

            # 5. 加载历史
            history_data = self.session_memory.get_history(session_id)
            initial_messages = []
            for item in history_data:
                if item["role"] == "user":
                    initial_messages.append(HumanMessage(content=item["content"]))
                elif item["role"] == "assistant":
                    initial_messages.append(AIMessage(content=item["content"]))

            current_messages = initial_messages + [HumanMessage(content=query)]
            mem_block = await self._memory_block(user_id, query)
            if mem_block:
                current_messages.insert(0, SystemMessage(content=mem_block))

            # 6. 流式输出
            full_output = ""
            async for chunk_or_message, metadata in agent.astream(
                {"messages": current_messages},
                stream_mode="messages",
            ):
                if isinstance(chunk_or_message, ToolMessage):
                    continue

                if isinstance(chunk_or_message, AIMessageChunk):
                    content = chunk_or_message.content

                    if hasattr(chunk_or_message, 'tool_calls') and chunk_or_message.tool_calls:
                        continue

                    if isinstance(content, str) and content:
                        reasoning_keywords = [
                            "让我先", "首先让我", "我需要", "我应该",
                            "现在我将", "我将调用", "让我查询",
                        ]
                        if any(kw in content for kw in reasoning_keywords):
                            continue

                        full_output += content
                        yield content

            # 7. 保存会话（仅记录到工作记忆；长期记忆在会话结束时由 commit_session_memory 统一提交）
            self.session_memory.add_message(session_id, "user", query)
            self.session_memory.add_message(session_id, "assistant", full_output)

        except Exception as e:
            log.error(f"[MainAgent] 单Agent异常: {e}", exc_info=True)
            full_output = full_output or f"分析过程中出现异常：{str(e)}"
            try:
                self.session_memory.add_message(session_id, "user", query)
            except:
                pass
            yield full_output
        finally:
            current_agent_name.reset(token)


if __name__ == '__main__':
    from agent.skills.skill_initializer import initialize_skills

    async def run_test():
        await initialize_skills()
        main = MainAgent()
        test_cases = [
            "你好",
            "系统总体情况怎么样",
        ]
        for query in test_cases:
            print(f"\n{'=' * 60}")
            print(f"💬 {query}")
            print(f"{'=' * 60}")
            async for chunk in main.get_stream(query):
                print(chunk, end="", flush=True)
            print("\n")
    asyncio.run(run_test())
