-- ============================================================
-- 在 RisingWave (4566) 上执行
-- 创建 PostgreSQL CDC Source + 6 个物化视图
-- 前置：PG 已建 agent_call_log 表 + publication (agent_cdc_pub)
--       PG 已开启 wal_level = logical
-- ============================================================

-- ============== 1. CDC Source：连接到 WSL PostgreSQL（5432）==============
-- 监控库独立于业务库：业务库在 Windows(5432, gis_db)，监控库在 WSL(5432, gis_db)
-- hostname 用 docker-compose 里的服务名 monitor-pg（同一网络，容器名直连，零配置）
CREATE SOURCE IF NOT EXISTS pg_agent_src WITH (
    connector = 'postgres-cdc',
    hostname = 'monitor-pg',
    port = '5432',
    username = 'postgres',
    password = '123',
    database.name = 'gis_db',          -- 监控库（Docker 容器 monitor-pg）
    schema.name = 'public',
    table.name = 'agent_call_log',
    publication.name = 'agent_cdc_pub'
);

-- ============== 2. 关联表（RW 里这张表自动同步 PG 变更）==============
CREATE TABLE IF NOT EXISTS agent_call_log (
    id BIGINT,
    event_id VARCHAR,
    event_time TIMESTAMP,
    event_type VARCHAR,
    session_id VARCHAR,
    user_id VARCHAR,
    agent_name VARCHAR,
    tool_name VARCHAR,
    skill_matched VARCHAR,
    query VARCHAR,
    duration_ms BIGINT,
    success BOOLEAN,
    error_msg VARCHAR,
    has_rag BOOLEAN,
    tool_calls_count INT,
    retrieved_docs INT,
    top_score DOUBLE,
    extra JSONB,
    PRIMARY KEY (id)
) FROM pg_agent_src TABLE 'public.agent_call_log';

-- ============== 3. 物化视图 1: 每分钟对话量 ==============
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_chat_qpm AS
SELECT
    window_start,
    window_end,
    COUNT(*) AS chat_count,
    COUNT(DISTINCT session_id) AS active_sessions,
    COUNT(DISTINCT user_id) AS active_users,
    AVG(duration_ms)::BIGINT AS avg_duration_ms,
    SUM(CASE WHEN success THEN 1 ELSE 0 END)::FLOAT / COUNT(*) AS success_rate
FROM TUMBLE(agent_call_log, event_time, INTERVAL '1 minute')
WHERE event_type = 'chat'
GROUP BY window_start, window_end;

-- ============== 4. 物化视图 2: Skill/模式 使用统计 ==============
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_skill_stats AS
SELECT
    COALESCE(skill_matched, agent_name) AS skill_or_mode,
    COUNT(*) AS total_count,
    SUM(CASE WHEN success THEN 1 ELSE 0 END) AS success_count,
    SUM(CASE WHEN success THEN 1 ELSE 0 END)::FLOAT / COUNT(*) AS success_rate,
    AVG(duration_ms)::BIGINT AS avg_duration_ms,
    MAX(duration_ms) AS max_duration_ms,
    MAX(event_time) AS last_used
FROM agent_call_log
WHERE event_type = 'chat'
GROUP BY COALESCE(skill_matched, agent_name);

-- ============== 5. 物化视图 3: 工具性能 ==============
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_tool_performance AS
SELECT
    tool_name,
    COUNT(*) AS call_count,
    AVG(duration_ms)::BIGINT AS avg_duration_ms,
    PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY duration_ms) AS p99_duration_ms,
    MAX(duration_ms) AS max_duration_ms,
    SUM(CASE WHEN success THEN 1 ELSE 0 END)::FLOAT / COUNT(*) AS success_rate
FROM agent_call_log
WHERE event_type = 'tool'
GROUP BY tool_name;

-- ============== 6. 物化视图 4: 最近1小时慢调用 ==============
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_slow_tools_1h AS
SELECT
    event_time,
    session_id,
    agent_name,
    tool_name,
    duration_ms,
    error_msg
FROM agent_call_log
WHERE event_type = 'tool'
  AND event_time > NOW() - INTERVAL '1 hour'
  AND duration_ms > 2000;

-- ============== 7. 物化视图 5: RAG 检索质量 ==============
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_rag_quality AS
SELECT
    COUNT(*) AS total_queries,
    SUM(CASE WHEN success THEN 1 ELSE 0 END) AS hit_count,
    SUM(CASE WHEN success THEN 1 ELSE 0 END)::FLOAT / COUNT(*) AS hit_rate,
    AVG(retrieved_docs)::DOUBLE AS avg_retrieved,
    AVG(top_score) AS avg_top_score,
    AVG(duration_ms)::BIGINT AS avg_duration_ms
FROM agent_call_log
WHERE event_type = 'rag'
  AND event_time > NOW() - INTERVAL '1 hour';

-- ============== 8. 物化视图 6: 会话级链路追踪 ==============
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_session_trace AS
SELECT
    session_id,
    event_time,
    agent_name,
    tool_name,
    duration_ms,
    success,
    ROW_NUMBER() OVER (
        PARTITION BY session_id
        ORDER BY event_time
    ) AS step
FROM agent_call_log
WHERE event_type = 'tool'
  AND event_time > NOW() - INTERVAL '24 hours';
