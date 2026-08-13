"""
B1 单元测试：验证 PgLogger 能否写入 agent_call_log 并被 RW 同步
运行：python test_pg_logger.py
"""
from utils.pg_logger import pg_logger


def main():
    print("=== B1 测试：PgLogger 写入验证 ===")

    # 1. 测试写入工具调用事件
    print("[1/3] 写入 tool 事件...")
    pg_logger.log_tool(
        session_id="test-b1-tool",
        agent_name="TestAgent",
        tool_name="query_soil",
        tool_args={"page": 1},
        duration_ms=350,
        success=True,
        result_size=1024,
    )
    print("    OK")

    # 2. 测试写入对话事件
    print("[2/3] 写入 chat 事件...")
    pg_logger.log_chat(
        session_id="test-b1-chat",
        user_id="test-user",
        query="海淀区有哪些酸化地块",
        agent_name="multi_agent",
        duration_ms=2500,
        success=True,
        routed_agents=["StatisticsAgent"],
        tool_calls_count=3,
    )
    print("    OK")

    # 3. 测试写入 RAG 事件
    print("[3/3] 写入 rag 事件...")
    pg_logger.log_rag(
        session_id="test-b1-rag",
        query="什么是土壤酸化",
        rewritten_query="土壤酸化的定义和原理",
        retrieved_docs=5,
        top_score=0.8923,
        duration_ms=1200,
        success=True,
    )
    print("    OK")

    print("\n=== 写入完成 ===")
    print("现在请去 RisingWave 验证：")
    print("  psql -h localhost -p 4566 -U root -d dev")
    print("  SELECT event_type, count(*) FROM agent_call_log GROUP BY event_type;")
    print("  SELECT * FROM mv_tool_performance;")
    print("  SELECT * FROM mv_skill_stats;")
    print("等 3~5 秒让 CDC 同步后再查。")


if __name__ == "__main__":
    main()
