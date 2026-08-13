-- ====================================================
-- 图层组管理表：保存 GeoServer 专题图配置
-- 用于替代前端硬编码的 themes/legends
-- ====================================================

CREATE TABLE IF NOT EXISTS geo_layer_group (
    id              BIGSERIAL PRIMARY KEY,
    code            VARCHAR(50)  NOT NULL UNIQUE,           -- 唯一编码: soil_type / rain / ...
    name            VARCHAR(100) NOT NULL,                  -- 显示名: 土壤分类图
    color           VARCHAR(20)  DEFAULT '#2d8a45',         -- 列表前小圆点颜色
    workspace       VARCHAR(50)  NOT NULL DEFAULT 'soil_data', -- GeoServer workspace
    layer_name      VARCHAR(100) NOT NULL,                  -- GeoServer 图层名: fujian_soli_classify
    sld_url         VARCHAR(500),                            -- SLD 样式文件 URL (GeoServer REST)
    sld_content     TEXT,                                   -- SLD 内容（LLM 上传后保存）
    center_lng      NUMERIC(10,6) DEFAULT 118.19,           -- 默认中心经度
    center_lat      NUMERIC(10,6) DEFAULT 26.07,            -- 默认中心纬度
    zoom            INTEGER DEFAULT 8,                       -- 默认缩放
    sort_order      INTEGER DEFAULT 0,                       -- 显示顺序
    is_active       SMALLINT DEFAULT 1,                      -- 是否启用
    description     VARCHAR(500),                            -- 描述
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE geo_layer_group IS 'GeoServer 专题图层组配置表';
COMMENT ON COLUMN geo_layer_group.code IS '唯一编码';
COMMENT ON COLUMN geo_layer_group.sld_url IS 'SLD URL（GeoServer 风格描述）';
COMMENT ON COLUMN geo_layer_group.sld_content IS 'SLD XML 内容（LLM 上传后保存）';

CREATE INDEX IF NOT EXISTS idx_geo_layer_group_active ON geo_layer_group(is_active, sort_order);

-- 初始化数据：迁移原 5 个硬编码专题图
INSERT INTO geo_layer_group (code, name, color, workspace, layer_name, sort_order, description)
VALUES
    ('soil_type', '土壤分类图', '#8B4513', 'soil_data', 'fujian_soli_classify', 1, '福建省土壤类型分布'),
    ('rain',      '年降雨图',   '#1E90FF', 'soil_data', 'fujian_soli_rain',      2, '年降水量分布'),
    ('slope',     '坡度图',     '#FF8C00', 'soil_data', 'fujian_soli_soil',      3, '地形坡度分级'),
    ('organic',   '有机质含量', '#228B22', 'soil_data', 'fujian_soli_youzhiji',  4, '土壤有机质含量分布'),
    ('acid',      '酸性分布',   '#DC143C', 'soil_data', 'xianqu_youji_acid',     5, '土壤酸碱性分布')
ON CONFLICT (code) DO NOTHING;
