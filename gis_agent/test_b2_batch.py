"""
B2 批量测试：触发多种工具 + RAG，丰富监控大屏数据
"""
import asyncio
import sys
import time

sys.path.insert(0, '.')

from agent.main_agent.MainAgent import MainAgent
from utils.pg_logger import pg_logger

# 多种问题，触发不同工具和 RAG
QUERIES = [
    "查询 pH 低于 5.5 的地块有哪些",
    "什么是土壤酸化",
    "系统总览数据",
    "查询有机质含量最高的地块",
    "茶树适宜性评价怎么做",
    "帮我分析一下土壤养分状况",
]


async def run_one(agent, query, idx):
    """单次对话"""
    session_id = f"batch-{idx}-{int(time.time())}"
    print(f"\n[{idx}/{len(QUERIES)}] Q: {query}")
    print(f"    session: {session_id}")

    chunks = []
    async for chunk in agent.get_stream(query, session_id=session_id, user_id="batch_tester"):
        chunks.append(chunk)

    output = "".join(chunks)
    print(f"    回复长度: {len(output)} 字符")
    return session_id


def verify_all():
    """查询所有统计数据"""
    import psycopg2
    print("\n" + "=" * 60)
    print(" RisingWave 监控统计汇总")
    print("=" * 60)

    conn = psycopg2.connect("host=localhost port=4566 dbname=dev user=root")
    conn.autocommit = True
    cur = conn.cursor()

    # 1. 总事件数
    cur.execute("SELECT event_type, count(*) FROM agent_call_log GROUP BY event_type ORDER BY count(*) DESC")
    print("\n[事件总数]")
    for et, cnt in cur.fetchall():
        print(f"  {et}: {cnt} 条")

    # 2. chat qpm
    print("\n[对话趋势 mv_chat_qpm]")
    cur.execute("SELECT window_start, chat_count, active_sessions, avg_duration_ms, success_rate FROM mv_chat_qpm ORDER BY window_start DESC LIMIT 10")
    for row in cur.fetchall():
        print(f"  {row}")

    # 3. 工具性能
    print("\n[工具性能 mv_tool_performance]")
    cur.execute("SELECT tool_name, call_count, avg_duration_ms, max_duration_ms, success_rate FROM mv_tool_performance ORDER BY call_count DESC")
    for row in cur.fetchall():
        print(f"  {row}")

    # 4. Skill 统计
    print("\n[Skill统计 mv_skill_stats]")
    cur.execute("SELECT * FROM mv_skill_stats ORDER BY call_count DESC LIMIT 10")
    cols = [d[0] for d in cur.description]
    print(f"  {cols}")
    for row in cur.fetchall():
        print(f"  {row}")

    # 5. 会话追踪
    print("\n[会话追踪 mv_session_trace]")
    cur.execute("SELECT session_id, event_type, agent_name, tool_name, duration_ms FROM mv_session_trace ORDER BY event_time DESC LIMIT 20")
    for row in cur.fetchall():
        print(f"  {row}")

    # 6. 慢调用
    print("\n[慢调用 mv_slow_tools_1h]")
    cur.execute("SELECT * FROM mv_slow_tools_1h ORDER BY duration_ms DESC LIMIT 5")
    cols = [d[0] for d in cur.description]
    print(f"  {cols}")
    for row in cur.fetchall():
        print(f"  {row}")

    # 7. RAG 质量
    print("\n[RAG质量 mv_rag_quality]")
    cur.execute("SELECT * FROM mv_rag_quality ORDER BY event_time DESC LIMIT 5")
    cols = [d[0] for d in cur.description]
    print(f"  {cols}")
    for row in cur.fetchall():
        print(f"  {row}")

    conn.close()
    print("\n" + "=" * 60)
    print(" 批量测试完成！去前端刷新监控大屏查看效果")
    print("=" * 60)


async def main():
    print("=" * 60)
    print(" B2 批量测试：6 个不同问题，丰富监控数据")
    print("=" * 60)
    print(f"PgLogger 启用状态: {pg_logger._enabled}")

    if not pg_logger._enabled:
        print("⚠️  PgLogger 未启用")
        return

    agent = MainAgent()

    for idx, query in enumerate(QUERIES, 1):
        await run_one(agent, query, idx)
        # 间隔 2 秒，让每条对话分布在不同时间窗口
        if idx < len(QUERIES):
            time.sleep(2)

    # 等 CDC 同步
    print("\n等待 8 秒让 CDC 同步 + 物化视图刷新...")
    time.sleep(8)

    # 汇总
    verify_all()


if __name__ == "__main__":
    asyncio.run(main())
