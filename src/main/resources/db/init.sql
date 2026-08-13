-- ====================================================
-- 数字土壤 WebGIS 数据库初始化脚本
-- 数据库：PostgreSQL + PostGIS
-- ====================================================

-- 启用 PostGIS 扩展
CREATE EXTENSION IF NOT EXISTS postgis;

-- ====================================================
-- 用户表（用户信息存储在 PostgreSQL 中）
-- 注册：手机号 + 验证码 + 密码
-- 登录：手机号 + 密码
-- 个人中心：完善 nickname、avatar、email、gender
-- ====================================================
CREATE TABLE IF NOT EXISTS sys_user (
    id          BIGSERIAL PRIMARY KEY,
    phone       VARCHAR(20)  NOT NULL UNIQUE,
    password    VARCHAR(255) NOT NULL,
    nickname    VARCHAR(50),
    avatar      VARCHAR(500),
    email       VARCHAR(100),
    gender      SMALLINT     DEFAULT 0,
    role        VARCHAR(20)  NOT NULL DEFAULT 'USER',
    status      SMALLINT     NOT NULL DEFAULT 1,
    deleted     SMALLINT     NOT NULL DEFAULT 0,
    create_time TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
    update_time TIMESTAMP    DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE sys_user IS '系统用户表';
COMMENT ON COLUMN sys_user.id IS '用户ID';
COMMENT ON COLUMN sys_user.phone IS '手机号（登录账号）';
COMMENT ON COLUMN sys_user.password IS '密码(BCrypt加密)';
COMMENT ON COLUMN sys_user.nickname IS '昵称';
COMMENT ON COLUMN sys_user.avatar IS '头像URL';
COMMENT ON COLUMN sys_user.email IS '邮箱';
COMMENT ON COLUMN sys_user.gender IS '性别(0未知/1男/2女)';
COMMENT ON COLUMN sys_user.role IS '角色(ADMIN/USER)';
COMMENT ON COLUMN sys_user.status IS '状态(0禁用/1启用)';
COMMENT ON COLUMN sys_user.deleted IS '逻辑删除(0正常/1删除)';

-- 插入默认管理员用户（手机号: 13800000000, 密码: admin123）
-- BCrypt加密后的密码，实际部署时请用程序生成
INSERT INTO sys_user (phone, password, nickname, role, status, gender)
VALUES ('13800000000', '$2a$10$N.zmdr9k7uOCQb376NoUnuTJ8iAt6Z5EHsM8lE9lBOsl7iAt6Z5Eh', '管理员', 'ADMIN', 1, 1)
ON CONFLICT (phone) DO NOTHING;

-- 插入测试普通用户（手机号: 13900000001, 密码: user123）
INSERT INTO sys_user (phone, password, nickname, role, status, gender)
VALUES ('13900000001', '$2a$10$N.zmdr9k7uOCQb376NoUnuTJ8iAt6Z5EHsM8lE9lBOsl7iAt6Z5Eh', '测试用户', 'USER', 1, 0)
ON CONFLICT (phone) DO NOTHING;

-- ====================================================
-- 土壤数据表
-- ====================================================
CREATE TABLE IF NOT EXISTS soil_data (
    id                    BIGSERIAL PRIMARY KEY,
    plot_code             VARCHAR(50),
    plot_name             VARCHAR(100),
    admin_code            VARCHAR(20),
    admin_name            VARCHAR(50),
    soil_type             VARCHAR(50),
    soil_texture          VARCHAR(50),
    ph                    NUMERIC(4,2),
    organic_matter        NUMERIC(8,3),
    total_nitrogen        NUMERIC(8,3),
    available_phosphorus  NUMERIC(8,3),
    available_potassium   NUMERIC(8,3),
    area                  NUMERIC(12,4),
    longitude             NUMERIC(10,6),
    latitude              NUMERIC(9,6),
    survey_date           TIMESTAMP,
    remark                TEXT,
    deleted               SMALLINT DEFAULT 0,
    create_time           TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    update_time           TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE soil_data IS '土壤数据表';
COMMENT ON COLUMN soil_data.plot_code IS '地块编号';
COMMENT ON COLUMN soil_data.plot_name IS '地块名称';
COMMENT ON COLUMN soil_data.admin_code IS '行政区划代码';
COMMENT ON COLUMN soil_data.admin_name IS '行政区划名称';
COMMENT ON COLUMN soil_data.soil_type IS '土壤类型';
COMMENT ON COLUMN soil_data.soil_texture IS '土壤质地';
COMMENT ON COLUMN soil_data.ph IS 'pH值';
COMMENT ON COLUMN soil_data.organic_matter IS '有机质含量(g/kg)';
COMMENT ON COLUMN soil_data.total_nitrogen IS '全氮含量(g/kg)';
COMMENT ON COLUMN soil_data.available_phosphorus IS '有效磷含量(mg/kg)';
COMMENT ON COLUMN soil_data.available_potassium IS '速效钾含量(mg/kg)';
COMMENT ON COLUMN soil_data.area IS '地块面积(亩)';
COMMENT ON COLUMN soil_data.longitude IS '经度(WGS84)';
COMMENT ON COLUMN soil_data.latitude IS '纬度(WGS84)';

-- 普通索引
CREATE INDEX IF NOT EXISTS idx_soil_plot_code ON soil_data(plot_code);
CREATE INDEX IF NOT EXISTS idx_soil_admin_code ON soil_data(admin_code);
CREATE INDEX IF NOT EXISTS idx_soil_soil_type ON soil_data(soil_type);
CREATE INDEX IF NOT EXISTS idx_soil_ph ON soil_data(ph);
CREATE INDEX IF NOT EXISTS idx_soil_lng_lat ON soil_data(longitude, latitude);

-- ====================================================
-- 插入测试土壤数据
-- ====================================================
INSERT INTO soil_data (plot_code, plot_name, admin_code, admin_name, soil_type, soil_texture, ph, organic_matter,
                        total_nitrogen, available_phosphorus, available_potassium, area, longitude, latitude, survey_date)
VALUES
('DS-001', '东部地块A', '350102', '鼓楼区', '红壤', '壤土', 5.2, 18.5, 1.2, 15.3, 120.5, 150.0, 119.3000, 26.0800, '2024-03-15'),
('DS-002', '东部地块B', '350102', '鼓楼区', '红壤', '砂壤土', 5.8, 15.2, 1.0, 12.1, 98.6, 200.0, 119.3050, 26.0850, '2024-03-16'),
('DS-003', '西部地块A', '350103', '台江区', '黄壤', '黏土', 6.5, 22.3, 1.5, 18.7, 150.3, 180.0, 119.3100, 26.0700, '2024-03-20'),
('DS-004', '西部地块B', '350103', '台江区', '黄壤', '壤土', 6.8, 25.1, 1.6, 20.2, 165.8, 220.0, 119.3150, 26.0750, '2024-03-21'),
('DS-005', '北部地块A', '350111', '晋安区', '砖红壤', '壤土', 7.2, 30.5, 2.0, 25.5, 200.1, 300.0, 119.3200, 26.1000, '2024-04-01'),
('DS-006', '北部地块B', '350111', '晋安区', '砖红壤', '砂壤土', 7.0, 28.8, 1.8, 22.3, 185.6, 250.0, 119.3250, 26.1050, '2024-04-02'),
('DS-007', '南部地块A', '350104', '仓山区', '赤红壤', '黏壤土', 7.5, 20.1, 1.3, 16.8, 140.2, 180.0, 119.3300, 26.0300, '2024-04-10'),
('DS-008', '南部地块B', '350104', '仓山区', '赤红壤', '壤土', 7.8, 19.5, 1.2, 15.5, 135.8, 200.0, 119.3350, 26.0350, '2024-04-11'),
('DS-009', '中部地块A', '350102', '鼓楼区', '潮土', '砂壤土', 6.3, 24.0, 1.5, 19.5, 160.5, 260.0, 119.3000, 26.0900, '2024-04-20'),
('DS-010', '中部地块B', '350102', '鼓楼区', '潮土', '壤土', 6.5, 26.3, 1.7, 21.0, 175.2, 280.0, 119.3050, 26.0950, '2024-04-21'),
('DS-011', '远郊地块A', '350105', '马尾区', '棕壤', '砂壤土', 5.0, 12.5, 0.8, 10.2, 80.5, 350.0, 119.4500, 26.0000, '2024-05-01'),
('DS-012', '远郊地块B', '350105', '马尾区', '棕壤', '砂土', 4.8, 10.8, 0.7, 8.5, 65.3, 400.0, 119.4550, 26.0050, '2024-05-02'),
('DS-013', '郊区地块A', '350121', '闽侯县', '红壤', '黏土', 7.0, 18.2, 1.1, 14.5, 125.0, 320.0, 119.1400, 26.0700, '2024-05-10'),
('DS-014', '郊区地块B', '350121', '闽侯县', '红壤', '壤土', 7.3, 17.5, 1.0, 13.8, 118.5, 300.0, 119.1450, 26.0750, '2024-05-11'),
('DS-015', '东北地块A', '350112', '长乐区', '黄壤', '壤土', 6.0, 23.5, 1.4, 17.8, 145.5, 280.0, 119.5200, 25.9600, '2024-05-20'),
('DS-016', '东北地块B', '350112', '长乐区', '黄壤', '砂壤土', 5.8, 21.0, 1.3, 15.2, 130.2, 300.0, 119.5250, 25.9650, '2024-05-21')
ON CONFLICT DO NOTHING;

-- 更新序列
SELECT setval('soil_data_id_seq', (SELECT COALESCE(MAX(id), 0) FROM soil_data));
SELECT setval('sys_user_id_seq', (SELECT COALESCE(MAX(id), 0) FROM sys_user));
