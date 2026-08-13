"""会话记忆 —— Redis（自动降级为内存存储）"""

import os
import json
from collections import defaultdict

from utils.logger_tool import get_logger

log = get_logger(__name__)


class SessionMemory:
    def __init__(self):
        self._use_redis = False
        self._fallback_store = defaultdict(list)  # 内存降级存储

        try:
            import redis
            self.redis = redis.Redis(
                host=os.getenv("REDIS_HOST", "localhost"),
                port=int(os.getenv("REDIS_PORT", 6379)),
                db=int(os.getenv("REDIS_DB", 2)),
                password=os.getenv("REDIS_PASSWORD", "") or None,
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2,
            )
            self.redis.ping()
            self._use_redis = True
            log.info("Redis 连接成功")
        except Exception as e:
            log.warning(f"Redis 不可用，降级为内存存储: {e}")

    def get_history(self, session_id: str) -> list:
        if self._use_redis:
            try:
                key = f"gis:session:{session_id}:history"
                raw_data = self.redis.lrange(key, 0, -1)
                return [json.loads(item) for item in reversed(raw_data)]
            except Exception:
                pass
        # 降级：内存存储
        return list(reversed(self._fallback_store.get(session_id, [])))

    def add_message(self, session_id: str, role: str, content: str, ttl: int = 7200):
        if self._use_redis:
            try:
                key = f"gis:session:{session_id}:history"
                pipe = self.redis.pipeline()
                pipe.lpush(key, json.dumps({"role": role, "content": content}, ensure_ascii=False))
                pipe.ltrim(key, 0, 19)
                pipe.expire(key, ttl)
                pipe.execute()
                return
            except Exception:
                pass
        # 降级：内存存储（保留最近 20 条）
        history = self._fallback_store[session_id]
        history.append({"role": role, "content": content})
        if len(history) > 20:
            self._fallback_store[session_id] = history[-20:]
