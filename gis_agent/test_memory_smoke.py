"""记忆三保险冒烟测试（跑完可删）。

需要先启动主 API：python API/main.py  (端口 8001)
观察主 API 终端日志里的 [Memory Guard] 行。

流程：
  1) 会话 A 发 3 轮（进行中，不应写长期记忆）
  2) 切到会话 B 发 1 轮 → 触发「新会话」保险，自动提交 A
  3) 显式 POST /api/chat/commit 提交 B → 验证显式保险
"""
import json
import urllib.request

BASE = "http://127.0.0.1:8001/api"


def _post(path: str, payload: dict) -> dict:
    body = json.dumps(payload).encode()
    req = urllib.request.Request(
        BASE + path, data=body, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode())


def chat(session_id: str, user_id: str, query: str) -> None:
    resp = _post("/chat", {"session_id": session_id, "user_id": user_id, "query": query})
    content = (resp.get("data") or {}).get("content", "")
    print(f"[{session_id}] {query!r} -> {content[:60]}...")


if __name__ == "__main__":
    # 1) 会话 A：多轮对话（进行中，长期记忆不应写入）
    chat("smoke_A", "u1", "我是黑龙江黑土区的农户，地块编号 123。")
    chat("smoke_A", "u1", "今年土壤有机质下降了，怎么办？")
    chat("smoke_A", "u1", "推荐我用什么有机肥？")
    print("\n== 会话 A 已发 3 轮；此时长期记忆不应有 A 的内容 ==")

    # 2) 切到会话 B → 触发「新会话」保险，自动提交 A
    chat("smoke_B", "u1", "你好，换个话题。")
    print("\n== 会话 B 已发，主 API 日志应出现：[Memory Guard] 已自动提交会话 smoke_A ==")

    # 3) 显式提交 B → 验证「显式」保险
    resp = _post("/chat/commit", {"session_id": "smoke_B", "user_id": "u1"})
    print("\n== 显式提交 smoke_B 结果：", resp, "==")
    print("若看到 committed>0 且日志有 Memory Guard 提交 smoke_B，三保险全部验证通过。")
