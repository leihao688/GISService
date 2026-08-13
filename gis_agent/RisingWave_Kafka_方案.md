# RisingWave + Kafka 集成方案：Agent 调用链路实时分析

## 一、方案目标

把现有 Agent 系统每次产生的"调用事件"（对话、工具调用、Skill 路由、RAG 检索）作为数据流，
通过 Kafka 采集 → RisingWave 实时计算，构建一套**可持久化、可查询、可可视化**的监控分析能力。

### 解决的现有痛点

当前 [skill_optimizer.py](agent/skills/skill_optimizer.py) 存在的问题：
- 数据只存在内存里（`self.performance_log`），重启即丢失
- 只记录 Skill 维度，记录不到具体工具调用、耗时分布
- 无法跨时间聚合（如"最近 1 小时 vs 昨天"）
- 没有并发安全，多请求会互相覆盖

接入流处理后，这些问题全部解决。

---

## 二、整体架构

```
┌──────────────────────────────────────────────────────────────┐
│                      GIS AI Agent 系统                        │
│                                                              │
│  ┌────────────┐   ┌─────────────┐   ┌──────────────────┐    │
│  │ MainAgent  │   │ Supervisor  │   │  middleware.py   │    │
│  │ (对话入口) │──▶│ (路由决策)  │──▶│  (工具调用埋点)  │    │
│  └────────────┘   └─────────────┘   └────────┬─────────┘    │
│        │                │                    │              │
│        │          ┌─────┴──────┐             │              │
│        │          │ 4 个子Agent │             │              │
│        │          └────────────┘             │              │
│        │                                     ▼              │
│        │           新增：EventCollector（异步发送）          │
│        └──────────────────┬───────────────────────────┘     │
└───────────────────────────┼──────────────────────────────────┘
                            │ JSON 事件
                            ▼
                   ┌─────────────────┐
                   │     Kafka       │
                   │  (3 个 Topic)   │
                   └────────┬────────┘
                            │
                            ▼
                   ┌─────────────────┐
                   │  RisingWave     │
                   │ Source + MV     │
                   └────────┬────────┘
                            │
              ┌─────────────┼─────────────┐
              ▼             ▼             ▼
        ┌──────────┐  ┌──────────┐  ┌──────────────┐
        │ 实时统计 │  │ 性能监控 │  │  慢查询分析  │
        │  (QPS)   │  │(成功率)  │  │ (P99耗时)    │
        └──────────┘  └──────────┘  └──────────────┘
                            │
                            ▼
                   ┌─────────────────┐
                   │  FastAPI 查询   │  ← 新增 /api/monitor/*
                   │  (供前端大屏)   │
                   └─────────────────┘
```

---

## 三、事件设计（Event Schema）

共 3 类事件，对应 3 个 Kafka Topic。

### Topic 1：`agent_chat_events`（对话事件）

用户每发一条消息产生 1 条。记录对话入口、路由结果、最终耗时。

```json
{
  "event_id": "uuid-xxxx",
  "event_time": "2026-07-31T10:30:00.123",
  "session_id": "sess_abc123",
  "user_id": "user_001",
  "query": "海淀区有哪些酸化地块",
  "query_length": 12,
  "mode": "multi_agent",
  "routed_agents": ["statistics", "knowledge"],
  "skill_matched": "acid_analysis",
  "total_duration_ms": 3500,
  "success": true,
  "error_msg": null,
  "has_rag": true,
  "tool_calls_count": 3
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| event_id | VARCHAR | 事件唯一 ID（主键） |
| event_time | TIMESTAMP | 事件时间（事件时间语义） |
| session_id | VARCHAR | 会话 ID |
| user_id | VARCHAR | 用户 ID |
| query | VARCHAR | 用户原始问题 |
| query_length | INT | 问题长度（便于统计） |
| mode | VARCHAR | 运行模式：multi_agent / single_agent |
| routed_agents | VARCHAR | Supervisor 路由了哪些子 Agent（JSON 数组字符串） |
| skill_matched | VARCHAR | 单 Agent 模式匹配到的 Skill |
| total_duration_ms | BIGINT | 整次对话总耗时 |
| success | BOOLEAN | 是否成功 |
| error_msg | VARCHAR | 失败原因 |
| has_rag | BOOLEAN | 是否触发了 RAG 检索 |
| tool_calls_count | INT | 本次对话工具调用次数 |

### Topic 2：`agent_tool_events`（工具调用事件）

每调用一次工具产生 1 条。这是性能分析的核心数据。

```json
{
  "event_id": "uuid-yyyy",
  "event_time": "2026-07-31T10:30:01.456",
  "session_id": "sess_abc123",
  "agent_name": "StatisticsAgent",
  "tool_name": "acid_analysis",
  "tool_args": {"ph_threshold": 5.5},
  "duration_ms": 850,
  "success": true,
  "error_msg": null,
  "result_size": 1024
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| event_id | VARCHAR | 事件唯一 ID |
| event_time | TIMESTAMP | 事件时间 |
| session_id | VARCHAR | 所属会话 |
| agent_name | VARCHAR | 哪个 Agent 调用的（Supervisor/DataQueryAgent...） |
| tool_name | VARCHAR | 工具名（query_soil/get_statistics...） |
| tool_args | VARCHAR | 工具参数（JSON 字符串） |
| duration_ms | BIGINT | 工具执行耗时 |
| success | BOOLEAN | 是否成功 |
| error_msg | VARCHAR | 失败原因 |
| result_size | INT | 返回结果大小（字节） |

### Topic 3：`agent_rag_events`（RAG 检索事件）

每次 RAG 检索产生 1 条，用于分析知识库命中情况。

```json
{
  "event_id": "uuid-zzzz",
  "event_time": "2026-07-31T10:30:02.789",
  "session_id": "sess_abc123",
  "original_query": "什么是土壤酸化",
  "corrected_query": "什么是土壤酸化",
  "rewritten_query": "土壤酸化的定义和原理",
  "retrieved_docs": 5,
  "matched_after_filter": 3,
  "top_score": 0.8923,
  "duration_ms": 1200,
  "hit": true
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| event_id | VARCHAR | 事件唯一 ID |
| event_time | TIMESTAMP | 事件时间 |
| session_id | VARCHAR | 所属会话 |
| original_query | VARCHAR | 原始问题 |
| corrected_query | VARCHAR | 纠错后的问题 |
| rewritten_query | VARCHAR | 重写后的问题 |
| retrieved_docs | INT | 检索召回的文档数 |
| matched_after_filter | INT | 关键词过滤后剩余数 |
| top_score | DOUBLE | 最高 RRF 分数 |
| duration_ms | BIGINT | 检索耗时 |
| hit | BOOLEAN | 是否命中（有相关内容） |

---

## 四、RisingWave 建表 SQL

### 4.1 创建 Source（对接 Kafka）

```sql
-- 对话事件 Source
CREATE SOURCE agent_chat_events (
    event_id VARCHAR,
    event_time TIMESTAMP,
    session_id VARCHAR,
    user_id VARCHAR,
    query VARCHAR,
    query_length INT,
    mode VARCHAR,
    routed_agents VARCHAR,
    skill_matched VARCHAR,
    total_duration_ms BIGINT,
    success BOOLEAN,
    error_msg VARCHAR,
    has_rag BOOLEAN,
    tool_calls_count INT
) WITH (
    connector = 'kafka',
    topic = 'agent_chat_events',
    properties.bootstrap.server = 'localhost:9092',
    scan.startup.mode = 'latest',
    format = 'json'
);
```

```sql
-- 工具调用事件 Source
CREATE SOURCE agent_tool_events (
    event_id VARCHAR,
    event_time TIMESTAMP,
    session_id VARCHAR,
    agent_name VARCHAR,
    tool_name VARCHAR,
    tool_args VARCHAR,
    duration_ms BIGINT,
    success BOOLEAN,
    error_msg VARCHAR,
    result_size INT
) WITH (
    connector = 'kafka',
    topic = 'agent_tool_events',
    properties.bootstrap.server = 'localhost:9092',
    scan.startup.mode = 'latest',
    format = 'json'
);
```

```sql
-- RAG 检索事件 Source
CREATE SOURCE agent_rag_events (
    event_id VARCHAR,
    event_time TIMESTAMP,
    session_id VARCHAR,
    original_query VARCHAR,
    corrected_query VARCHAR,
    rewritten_query VARCHAR,
    retrieved_docs INT,
    matched_after_filter INT,
    top_score DOUBLE,
    duration_ms BIGINT,
    hit BOOLEAN
) WITH (
    connector = 'kafka',
    topic = 'agent_rag_events',
    properties.bootstrap.server = 'localhost:9092',
    scan.startup.mode = 'latest',
    format = 'json'
);
```

### 4.2 核心物化视图（MV）

#### MV1：实时对话 QPS（每分钟）

```sql
CREATE MATERIALIZED VIEW mv_chat_qpm AS
SELECT
    window_start,
    window_end,
    COUNT(*) AS chat_count,
    COUNT(DISTINCT session_id) AS active_sessions,
    COUNT(DISTINCT user_id) AS active_users,
    AVG(total_duration_ms) AS avg_duration_ms,
    SUM(CASE WHEN success THEN 1 ELSE 0 END)::FLOAT / COUNT(*) AS success_rate
FROM TUMBLE(agent_chat_events, event_time, INTERVAL '1 minute')
GROUP BY window_start, window_end;
```

#### MV2：各 Skill 使用频次与成功率（累计）

替代 [skill_optimizer.py](agent/skills/skill_optimizer.py) 的内存统计。

```sql
CREATE MATERIALIZED VIEW mv_skill_stats AS
SELECT
    COALESCE(skill_matched, mode) AS skill_or_mode,
    COUNT(*) AS total_count,
    SUM(CASE WHEN success THEN 1 ELSE 0 END) AS success_count,
    SUM(CASE WHEN success THEN 1 ELSE 0 END)::FLOAT / COUNT(*) AS success_rate,
    AVG(total_duration_ms) AS avg_duration_ms,
    MAX(total_duration_ms) AS max_duration_ms,
    MAX(event_time) AS last_used
FROM agent_chat_events
GROUP BY COALESCE(skill_matched, mode);
```

#### MV3：工具调用性能 TOP（按工具维度）

找出最慢的工具，定位性能瓶颈。

```sql
CREATE MATERIALIZED VIEW mv_tool_performance AS
SELECT
    tool_name,
    COUNT(*) AS call_count,
    AVG(duration_ms) AS avg_duration_ms,
    -- 近似 P99（用百分位函数）
    APPROX_PERCENTILE(duration_ms, 0.99) AS p99_duration_ms,
    MAX(duration_ms) AS max_duration_ms,
    SUM(CASE WHEN success THEN 1 ELSE 0 END)::FLOAT / COUNT(*) AS success_rate,
    AVG(result_size) AS avg_result_size
FROM agent_tool_events
GROUP BY tool_name;
```

#### MV4：最近 1 小时慢调用 Top 20

用于实时发现卡顿。

```sql
CREATE MATERIALIZED VIEW mv_slow_tools_1h AS
SELECT
    event_time,
    session_id,
    agent_name,
    tool_name,
    duration_ms,
    error_msg
FROM agent_tool_events
WHERE event_time > NOW() - INTERVAL '1 hour'
  AND duration_ms > 2000
ORDER BY duration_ms DESC
LIMIT 20;
```

#### MV5：RAG 检索质量监控

分析知识库命中率和检索效果。

```sql
CREATE MATERIALIZED VIEW mv_rag_quality AS
SELECT
    COUNT(*) AS total_queries,
    SUM(CASE WHEN hit THEN 1 ELSE 0 END) AS hit_count,
    SUM(CASE WHEN hit THEN 1 ELSE 0 END)::FLOAT / COUNT(*) AS hit_rate,
    AVG(retrieved_docs) AS avg_retrieved,
    AVG(matched_after_filter) AS avg_matched,
    AVG(top_score) AS avg_top_score,
    AVG(duration_ms) AS avg_duration_ms
FROM agent_rag_events
WHERE event_time > NOW() - INTERVAL '1 hour';
```

#### MV6：会话级链路追踪（工具调用明细）

把一次会话的所有工具调用拼起来，便于排查单次对话的问题。

```sql
CREATE MATERIALIZED VIEW mv_session_trace AS
SELECT
    session_id,
    event_time,
    agent_name,
    tool_name,
    duration_ms,
    success,
    -- 用 ROW_NUMBER 按时间排序
    ROW_NUMBER() OVER (
        PARTITION BY session_id
        ORDER BY event_time
    ) AS step
FROM agent_tool_events
WHERE event_time > NOW() - INTERVAL '24 hours';
```

---

## 五、Python 端实现（Kafka Producer）

### 5.1 新增依赖

在 [requirements.txt](requirements.txt) 增加：

```text
confluent-kafka>=2.5.0
```

### 5.2 新增 `utils/event_collector.py`（事件采集器）

异步、非阻塞、失败不影响主流程。

```python
"""事件采集器 —— 把 Agent 运行事件异步发送到 Kafka"""
import json
import uuid
import asyncio
import time
from datetime import datetime, timezone
from typing import Optional

from confluent_kafka import Producer
from utils.logger_tool import get_logger
from config import settings

logger = get_logger(__name__)


class EventCollector:
    """单例：异步采集 Agent 事件到 Kafka"""

    _instance = None
    _producer: Optional[Producer] = None
    _enabled = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init_producer()
        return cls._instance

    def _init_producer(self):
        try:
            self._producer = Producer({
                "bootstrap.servers": settings.kafka_servers,
                "client.id": "gis-agent-collector",
                # 发送失败时只记日志，不阻塞主流程
                "error_cb": lambda err: logger.error(f"[Kafka] 错误: {err}"),
            })
            self._enabled = True
            logger.info(f"[EventCollector] Kafka 连接成功: {settings.kafka_servers}")
        except Exception as e:
            logger.warning(f"[EventCollector] Kafka 不可用，事件将丢弃: {e}")
            self._enabled = False

    def _send(self, topic: str, payload: dict):
        """底层发送（同步投递到本地队列，异步网络发送）"""
        if not self._enabled or self._producer is None:
            return
        try:
            value = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
            self._producer.produce(topic, value=value)
            # 轮询一下，触发回调
            self._producer.poll(0)
        except Exception as e:
            logger.error(f"[EventCollector] 发送失败 topic={topic}: {e}")

    async def emit_chat(
        self,
        session_id: str,
        user_id: str,
        query: str,
        mode: str,
        total_duration_ms: int,
        success: bool,
        routed_agents: list = None,
        skill_matched: str = None,
        has_rag: bool = False,
        tool_calls_count: int = 0,
        error_msg: str = None,
    ):
        payload = {
            "event_id": str(uuid.uuid4()),
            "event_time": datetime.now(timezone.utc).isoformat(),
            "session_id": session_id,
            "user_id": user_id,
            "query": query,
            "query_length": len(query),
            "mode": mode,
            "routed_agents": json.dumps(routed_agents or [], ensure_ascii=False),
            "skill_matched": skill_matched,
            "total_duration_ms": total_duration_ms,
            "success": success,
            "error_msg": error_msg,
            "has_rag": has_rag,
            "tool_calls_count": tool_calls_count,
        }
        await asyncio.to_thread(self._send, "agent_chat_events", payload)

    async def emit_tool_call(
        self,
        session_id: str,
        agent_name: str,
        tool_name: str,
        tool_args: dict,
        duration_ms: int,
        success: bool,
        result_size: int = 0,
        error_msg: str = None,
    ):
        payload = {
            "event_id": str(uuid.uuid4()),
            "event_time": datetime.now(timezone.utc).isoformat(),
            "session_id": session_id,
            "agent_name": agent_name,
            "tool_name": tool_name,
            "tool_args": json.dumps(tool_args, ensure_ascii=False, default=str),
            "duration_ms": duration_ms,
            "success": success,
            "error_msg": error_msg,
            "result_size": result_size,
        }
        await asyncio.to_thread(self._send, "agent_tool_events", payload)

    async def emit_rag(
        self,
        session_id: str,
        original_query: str,
        corrected_query: str,
        rewritten_query: str,
        retrieved_docs: int,
        matched_after_filter: int,
        top_score: float,
        duration_ms: int,
        hit: bool,
    ):
        payload = {
            "event_id": str(uuid.uuid4()),
            "event_time": datetime.now(timezone.utc).isoformat(),
            "session_id": session_id,
            "original_query": original_query,
            "corrected_query": corrected_query,
            "rewritten_query": rewritten_query,
            "retrieved_docs": retrieved_docs,
            "matched_after_filter": matched_after_filter,
            "top_score": top_score,
            "duration_ms": duration_ms,
            "hit": hit,
        }
        await asyncio.to_thread(self._send, "agent_rag_events", payload)

    def flush(self):
        if self._producer:
            self._producer.flush(timeout=2)


event_collector = EventCollector()
```

### 5.3 config.py 增加配置

在 [config.py](config.py) 的 `Settings` 类增加：

```python
# Kafka / RisingWave 配置
kafka_servers: str = "localhost:9092"
risingwave_host: str = "localhost"
risingwave_port: int = 4566
risingwave_database: str = "dev"
risingwave_user: str = "root"
```

### 5.4 改造 middleware.py（埋点）

在 [middleware.py](agent/tools/middleware.py) 接入埋点，关键改动是在工具调用前后计时：

```python
"""工具调用中间件 —— 日志监控 + Kafka 事件采集"""

import time
import contextvars
from typing import Callable

from langchain.agents.middleware import wrap_tool_call, before_model
from langchain.tools.tool_node import ToolCallRequest
from langchain_core.messages import ToolMessage
from langgraph.types import Command
from langchain.agents import AgentState
from langgraph.runtime import Runtime

from utils.logger_tool import get_logger
from utils.event_collector import event_collector

logger = get_logger(__name__)

current_agent_name = contextvars.ContextVar("current_agent_name", default="unknown")
current_session_id = contextvars.ContextVar("current_session_id", default="default")


@wrap_tool_call
async def monitor_tool_call(
    request: ToolCallRequest,
    handler: Callable[[ToolCallRequest], ToolMessage | Command],
) -> ToolMessage | Command:
    agent_name = current_agent_name.get()
    session_id = current_session_id.get()
    tool_name = request.tool_call["name"]
    tool_args = request.tool_call["args"]

    logger.info(f"[{agent_name}] 调用工具: {tool_name}, 参数: {tool_args}")

    start = time.time()
    result_size = 0
    try:
        result = await handler(request)
        # 计算返回结果大小
        if hasattr(result, "content"):
            result_size = len(str(result.content))
        duration_ms = int((time.time() - start) * 1000)
        logger.info(f"[{agent_name}] 工具 {tool_name} 执行成功 ({duration_ms}ms)")

        # 上报事件（异步，不阻塞）
        await event_collector.emit_tool_call(
            session_id=session_id,
            agent_name=agent_name,
            tool_name=tool_name,
            tool_args=tool_args,
            duration_ms=duration_ms,
            success=True,
            result_size=result_size,
        )
        return result
    except Exception as e:
        duration_ms = int((time.time() - start) * 1000)
        logger.error(f"[{agent_name}] 工具 {tool_name} 调用失败: {str(e)}")

        await event_collector.emit_tool_call(
            session_id=session_id,
            agent_name=agent_name,
            tool_name=tool_name,
            tool_args=tool_args,
            duration_ms=duration_ms,
            success=False,
            error_msg=str(e),
        )
        raise e


@before_model
def log_before_model(state: AgentState, runtime: Runtime):
    return None
```

### 5.5 改造 MainAgent（上报对话事件）

在 [MainAgent.py](agent/main_agent/MainAgent.py) 的两个流式方法开头记录开始时间，
结束时上报 `emit_chat`：

```python
async def _multi_agent_stream(self, query, session_id="default", user_id="default"):
    token = current_agent_name.set("Supervisor")
    token2 = current_session_id.set(session_id)  # 新增：供 middleware 读取
    start = time.time()
    routed_agents = []
    full_output = ""
    success = True
    error_msg = None
    try:
        # ... 原有逻辑（过程中收集 routed_agents）...
        pass
    except Exception as e:
        success = False
        error_msg = str(e)
        raise
    finally:
        duration_ms = int((time.time() - start) * 1000)
        await event_collector.emit_chat(
            session_id=session_id,
            user_id=user_id,
            query=query,
            mode="multi_agent",
            total_duration_ms=duration_ms,
            success=success,
            routed_agents=routed_agents,
            has_rag=full_output != "",
            error_msg=error_msg,
        )
        current_agent_name.reset(token)
        current_session_id.reset(token2)
```

### 5.6 改造 RagService（上报检索事件）

在 [Rag_service.py](rag/Rag_service.py) 的 `get_summary` 里加入埋点（统计检索召回数、命中情况）。

---

## 六、新增监控查询 API

新增 [API/monitor.py](API/monitor.py)，从 RisingWave 查询物化视图，供前端大屏调用：

```python
"""监控查询 API —— 从 RisingWave 读取实时统计"""
import psycopg2
from fastapi import APIRouter
from config import settings
from models.schema import ChatResponse

router = APIRouter(prefix="/api/monitor", tags=["Agent 监控"])
_conn = None


def _get_conn():
    global _conn
    if _conn is None or _conn.closed:
        _conn = psycopg2.connect(
            host=settings.risingwave_host,
            port=settings.risingwave_port,
            database=settings.risingwave_database,
            user=settings.risingwave_user,
            password="",
        )
    return _conn


def _query(sql: str) -> list:
    cur = _get_conn().cursor()
    cur.execute(sql)
    cols = [d[0] for d in cur.description]
    rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    cur.close()
    return rows


@router.get("/qpm")
async def chat_qpm():
    """最近 30 分钟每分钟对话量"""
    data = _query("""
        SELECT window_start, window_end, chat_count, active_sessions,
               active_users, avg_duration_ms, success_rate
        FROM mv_chat_qpm
        ORDER BY window_start DESC
        LIMIT 30
    """)
    return {"code": 200, "data": data}


@router.get("/skills")
async def skill_stats():
    """各 Skill 使用统计"""
    data = _query("SELECT * FROM mv_skill_stats ORDER BY total_count DESC")
    return {"code": 200, "data": data}


@router.get("/tools")
async def tool_performance():
    """工具调用性能"""
    data = _query("SELECT * FROM mv_tool_performance ORDER BY avg_duration_ms DESC")
    return {"code": 200, "data": data}


@router.get("/slow-tools")
async def slow_tools():
    """最近 1 小时慢调用"""
    data = _query("SELECT * FROM mv_slow_tools_1h")
    return {"code": 200, "data": data}


@router.get("/rag")
async def rag_quality():
    """RAG 检索质量"""
    data = _query("SELECT * FROM mv_rag_quality")
    return {"code": 200, "data": data}


@router.get("/trace/{session_id}")
async def session_trace(session_id: str):
    """单次会话的工具调用链路"""
    data = _query(f"""
        SELECT step, event_time, agent_name, tool_name, duration_ms, success
        FROM mv_session_trace
        WHERE session_id = '{session_id}'
        ORDER BY step
    """)
    return {"code": 200, "data": data}
```

在 [API/main.py](API/main.py) 注册路由：

```python
from API.monitor import router as monitor_router
app.include_router(monitor_router)
```

新增依赖：

```text
psycopg2-binary>=2.9.9
```

---

## 七、部署步骤（Docker Compose 一键启动）

新增 `docker-compose-monitor.yml`，用 Docker 一键起 Kafka + RisingWave：

```yaml
version: "3.8"
services:
  kafka:
    image: bitnami/kafka:3.7
    ports:
      - "9092:9092"
    environment:
      KAFKA_CFG_NODE_ID: 1
      KAFKA_CFG_PROCESS_ROLES: controller,broker
      KAFKA_CFG_LISTENERS: PLAINTEXT://:9092,CONTROLLER://:9093
      KAFKA_CFG_ADVERTISED_LISTENERS: PLAINTEXT://localhost:9092
      KAFKA_CFG_CONTROLLER_LISTENER_NAMES: CONTROLLER
      KAFKA_CFG_LISTENER_SECURITY_PROTOCOL_MAP: CONTROLLER:PLAINTEXT,PLAINTEXT:PLAINTEXT
      KAFKA_CFG_CONTROLLER_QUORUM_VOTERS: 1@kafka:9093
      ALLOW_PLAINTEXT_LISTENER: "yes"

  risingwave:
    image: risingwavelabs/risingwave:v1.10.0
    ports:
      - "4566:4566"
      - "5691:5691"
    command: "standalone"
    depends_on:
      - kafka
```

启动：

```bash
docker compose -f docker-compose-monitor.yml up -d
```

然后执行一次性的 SQL 建表脚本（第四节的 SQL）即可。

---

## 八、价值与亮点总结

| 能力 | 改造前（现状） | 改造后 |
|------|---------------|--------|
| 数据持久化 | 内存，重启丢失 | RisingWave 持久化 |
| 统计维度 | 只有 Skill | 对话/工具/RAG 三层 |
| 跨时间对比 | 不支持 | 任意时间窗口 |
| 实时性 | 无 | 秒级延迟 |
| 慢查询定位 | 无法发现 | P99 + 慢调用榜 |
| 故障排查 | 看日志 | 会话级链路追踪 |
| 可视化 | 无 | 可接 Grafana / 自建大屏 |

**适合在答辩/汇报中展示的演示动作：**
1. 连续问 Agent 几个问题
2. 打开监控接口 `/api/monitor/qpm` 看到实时对话量曲线
3. 看 `/api/monitor/tools` 发现"酸化分析工具最慢"
4. 看 `/api/monitor/trace/{session_id}` 还原一次对话的完整调用链

---

## 九、工作量评估

| 任务 | 文件 |
|------|------|
| 新增事件采集器 | `utils/event_collector.py`（新增） |
| 改造中间件埋点 | `agent/tools/middleware.py`（改动 ~20 行） |
| 改造 MainAgent 埋点 | `agent/main_agent/MainAgent.py`（改动 ~15 行） |
| 改造 RagService 埋点 | `rag/Rag_service.py`（改动 ~10 行） |
| 新增监控查询接口 | `API/monitor.py`（新增） |
| 配置项 | `config.py`（增加 6 行） |
| 依赖 | `requirements.txt`（增加 2 行） |
| 部署 | `docker-compose-monitor.yml`（新增） |
| SQL 建表 | `sql/risingwave_init.sql`（新增） |

整体改动集中在**新增文件**和**少数埋点**，对现有业务逻辑零侵入。
