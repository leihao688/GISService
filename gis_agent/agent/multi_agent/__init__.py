"""多Agent协作系统 —— Supervisor 模式

注意：SupervisorGraph 不在此处 re-export。原因是 agent.guardrails.guardrail
（图前置护栏）需导入本包的 state，若 __init__ 再急切导入 supervisor_graph，
会形成 guardrail → state → __init__ → supervisor_graph → guardrail 的循环导入。
需要时请显式：from agent.multi_agent.supervisor_graph import SupervisorGraph
"""

from agent.multi_agent.state import MultiAgentState
from agent.multi_agent.sub_agents import SubAgentFactory, supervisor_decision
