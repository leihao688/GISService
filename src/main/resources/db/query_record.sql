-- 查询记录表：保存用户在地图页发起的查询条件与结果概览
CREATE TABLE IF NOT EXISTS query_record (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL COMMENT '用户ID',
    record_name VARCHAR(120) COMMENT '查询记录名称（用户可自定义）',
    source VARCHAR(50) NOT NULL COMMENT '数据源：trsh_part / soil_data',
    query_params TEXT NOT NULL COMMENT '查询条件JSON字符串',
    result_count INT DEFAULT 0 COMMENT '查询结果条数',
    total_area NUMERIC(20,6) COMMENT '结果总面积（km²）',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE query_record IS '地图查询记录';

CREATE INDEX IF NOT EXISTS idx_query_record_user_id ON query_record(user_id);
CREATE INDEX IF NOT EXISTS idx_query_record_created_at ON query_record(created_at DESC);

