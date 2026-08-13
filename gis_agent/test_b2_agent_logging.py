"""
B2 测试：验证真实 Agent 调用的自动埋点
- 不启动完整 HTTP 服务，直接调用 MainAgent.get_stream
- 触发对话 + 工具调用 + RAG 检索
- 验证埋点数据写入 PG 并同步到 RW
"""
import asyncio
import sys
import time

# 确保能 import 项目模块
sys.path.insert(0, '.')

from agent.main_agent.MainAgent import MainAgent
from utils.pg_logger import pg_logger


async def test_chat_logging():
    """测试对话埋点：发一条真实问题，看 chat 事件是否写入"""
    print("[1/2] 发送测试对话...")
    agent = MainAgent()
    query = "查询 pH 低于 5.5 的地块"
    session_id = f"test-b2-{int(time.time())}"

    # 消费流（触发 get_stream 内的埋点）
    chunks = []
    async for chunk in agent.get_stream(query, session_id=session_id, user_id="test_user"):
        chunks.append(chunk)

    output = "".join(chunks)
    print(f"    Agent 回复长度: {len(output)} 字符")
    print(f"    会话ID: {session_id}")
    return session_id


def verify_rw(session_id: str):
    """验证 RW 物化视图有数据"""
    import psycopg2
    print("\n[2/2] 验证 RisingWave 物化视图...")

    try:
        conn = psycopg2.connect("host=localhost port=4566 dbname=dev user=root")
        conn.autocommit = True
        cur = conn.cursor()

        # 查 chat 事件
        cur.execute("SELECT event_type, count(*) FROM agent_call_log WHERE session_id=%s GROUP BY event_type", (session_id,))
        rows = cur.fetchall()
        print(f"    会话 {session_id} 的事件统计:")
        for et, cnt in rows:
            print(f"      {et}: {cnt} 条")

        # 查 mv_chat_qpm（等几秒让物化视图刷新）
        print("\n    等待 5 秒让物化视图刷新...")
        time.sleep(5)
        cur.execute("SELECT * FROM mv_chat_qpm ORDER BY window_start DESC LIMIT 3")
        cols = [d[0] for d in cur.description]
        print(f"    mv_chat_qpm 最近3条: {cols}")
        for row in cur.fetchall():
            print(f"      {row}")

        # 查 mv_tool_performance
        cur.execute("SELECT * FROM mv_tool_performance ORDER BY call_count DESC LIMIT 5")
        cols = [d[0] for d in cur.description]
        print(f"\n    mv_tool_performance TOP5: {cols}")
        for row in cur.fetchall():
            print(f"      {row}")

        conn.close()
        print("\n=== B2 验证完成 ===")
    except Exception as e:
        print(f"    查询失败: {e}")


async def main():
    print("=== B2 测试：Agent 自动埋点验证 ===\n")
    print(f"PgLogger 启用状态: {pg_logger._enabled}")

    if not pg_logger._enabled:
        print("⚠️  PgLogger 未启用，请先确认 PG 连接配置")
        return

    # 1. 发测试对话
    session_id = await test_chat_logging()

    # 2. 等 CDC 同步
    print("\n    等待 5 秒让 CDC 同步...")
    time.sleep(5)

    # 3. 验证 RW
    verify_rw(session_id)


if __name__ == "__main__":
    asyncio.run(main())
