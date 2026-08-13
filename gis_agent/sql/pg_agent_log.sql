-- ============================================================
-- 在 PostgreSQL (5432 业务库) 上执行
-- 建 Agent 调用明细表 + 开启 CDC 发布
-- 前置：wal_level 已是 logical
-- ============================================================

-- ============== 1. 建明细表（单表，用 event_type 区分类型）==============
CREATE TABLE IF NOT EXISTS agent_call_log (
    id BIGSERIAL PRIMARY KEY,
    event_id VARCHAR(64) UNIQUE NOT NULL,
    event_time TIMESTAMP NOT NULL DEFAULT NOW(),
    event_type VARCHAR(20) NOT NULL,    -- chat / tool / rag
    session_id VARCHAR(64),
    user_id VARCHAR(64),
    agent_name VARCHAR(64),
    tool_name VARCHAR(64),
    skill_matched VARCHAR(64),
    query TEXT,
    duration_ms BIGINT,
    success BOOLEAN,
    error_msg TEXT,
    has_rag BOOLEAN,
    tool_calls_count INT,
    retrieved_docs INT,
    top_score DOUBLE PRECISION,
    extra JSONB
);

-- 常用查询索引
CREATE INDEX IF NOT EXISTS idx_acl_session ON agent_call_log(session_id);
CREATE INDEX IF NOT EXISTS idx_acl_time ON agent_call_log(event_time DESC);
CREATE INDEX IF NOT EXISTS idx_acl_type ON agent_call_log(event_type);
CREATE INDEX IF NOT EXISTS idx_acl_tool ON agent_call_log(tool_name);

-- ============== 2. 创建 Publication（CDC 必需）==============
-- CDC 通过 publication 订阅表的变更
DROP PUBLICATION IF EXISTS agent_cdc_pub;
CREATE PUBLICATION agent_cdc_pub FOR TABLE agent_call_log;

-- ============== 3. 验证 ==============
-- 查看是否创建成功
-- SELECT * FROM pg_publication;
-- SELECT * FROM agent_call_log LIMIT 5;
