-- ====================================================
-- 数据库迁移脚本：将旧用户表结构改为手机号注册模式
-- 如果 sys_user 表已存在旧结构，执行此脚本进行迁移
-- ====================================================

-- 1. 删除旧的唯一约束（如果存在）
ALTER TABLE sys_user DROP CONSTRAINT IF EXISTS sys_user_username_key;

-- 2. 重命名旧字段并添加新字段
-- username -> 删除（用 phone 替代）
ALTER TABLE sys_user DROP COLUMN IF EXISTS username;
-- real_name -> 删除（用 nickname 替代）
ALTER TABLE sys_user DROP COLUMN IF EXISTS real_name;

-- 3. 添加新字段（使用 IF NOT EXISTS 安全方式）
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'sys_user' AND column_name = 'nickname') THEN
        ALTER TABLE sys_user ADD COLUMN nickname VARCHAR(50);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'sys_user' AND column_name = 'avatar') THEN
        ALTER TABLE sys_user ADD COLUMN avatar VARCHAR(500);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'sys_user' AND column_name = 'gender') THEN
        ALTER TABLE sys_user ADD COLUMN gender SMALLINT DEFAULT 0;
    END IF;
END $$;

-- 4. 确保 phone 字段有唯一约束
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'sys_user_phone_key') THEN
        ALTER TABLE sys_user ADD CONSTRAINT sys_user_phone_key UNIQUE (phone);
    END IF;
END $$;

-- 5. 更新注释
COMMENT ON TABLE sys_user IS '系统用户表（手机号注册）';
COMMENT ON COLUMN sys_user.phone IS '手机号（登录账号）';
COMMENT ON COLUMN sys_user.nickname IS '昵称';
COMMENT ON COLUMN sys_user.avatar IS '头像URL';
COMMENT ON COLUMN sys_user.gender IS '性别(0未知/1男/2女)';

-- 6. 插入测试数据（如果不存在）
INSERT INTO sys_user (phone, password, nickname, role, status, gender)
VALUES ('13800000000', '$2a$10$N.zmdr9k7uOCQb376NoUnuTJ8iAt6Z5EHsM8lE9lBOsl7iAt6Z5Eh', '管理员', 'ADMIN', 1, 1)
ON CONFLICT (phone) DO NOTHING;

INSERT INTO sys_user (phone, password, nickname, role, status, gender)
VALUES ('13900000001', '$2a$10$N.zmdr9k7uOCQb376NoUnuTJ8iAt6Z5EHsM8lE9lBOsl7iAt6Z5Eh', '测试用户', 'USER', 1, 0)
ON CONFLICT (phone) DO NOTHING;
