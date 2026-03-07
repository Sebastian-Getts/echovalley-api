-- 用户表（教师/管理员）
-- Table: t_users

CREATE TABLE IF NOT EXISTS t_users (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '用户ID',
    username VARCHAR(255) NOT NULL UNIQUE COMMENT '用户名',
    email VARCHAR(255) UNIQUE COMMENT '邮箱',
    hashed_password VARCHAR(255) NOT NULL COMMENT '加密后的密码',
    full_name VARCHAR(255) COMMENT '全名',
    is_active TINYINT(1) DEFAULT 1 COMMENT '是否激活',
    is_superuser TINYINT(1) DEFAULT 0 COMMENT '是否为超级管理员',
    created_at DATETIME(3) DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
    updated_at DATETIME(3) DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户表（教师/管理员）';

-- 创建索引
CREATE INDEX idx_users_username ON t_users(username);
CREATE INDEX idx_users_email ON t_users(email);
CREATE INDEX idx_users_is_active ON t_users(is_active);
CREATE INDEX idx_users_created_at ON t_users(created_at);

-- 注释
-- 用户表用于存储教师和管理员账号信息
-- username: 用户名，唯一
-- email: 邮箱，可选，唯一
-- hashed_password: 加密后的密码
-- full_name: 全名
-- is_active: 是否激活
-- is_superuser: 是否为超级管理员
-- created_at: 创建时间
-- updated_at: 更新时间

