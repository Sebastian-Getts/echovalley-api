-- 学生用户表
-- Table: t_students
-- 存储小程序中的学生用户信息

CREATE TABLE IF NOT EXISTS t_students (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT 'ID',
    student_id VARCHAR(50) NOT NULL UNIQUE COMMENT '学号',
    password_hash VARCHAR(255) NOT NULL COMMENT '密码哈希',
    real_name VARCHAR(50) COMMENT '真实姓名',
    grade TINYINT COMMENT '年级（7-9）',
    created_at DATETIME(3) DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
    updated_at DATETIME(3) DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户表';

-- 创建索引
CREATE INDEX idx_students_student_id ON t_students(student_id);
CREATE INDEX idx_students_grade ON t_students(grade);
CREATE INDEX idx_students_created_at ON t_students(created_at);

-- 注释
-- 用户表用于存储小程序中的学生用户信息
-- id: 主键ID
-- student_id: 学号，唯一标识
-- password_hash: 密码哈希值
-- real_name: 真实姓名
-- grade: 年级（7-9，对应初中七年级到九年级）
-- created_at: 创建时间
-- updated_at: 更新时间
