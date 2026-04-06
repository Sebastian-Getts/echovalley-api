-- 练习会话表
-- Table: t_practice_sessions
-- 存储学生的练习会话信息

CREATE TABLE IF NOT EXISTS t_practice_sessions (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '会话ID',
    user_id BIGINT NOT NULL COMMENT '学生ID',
    mode TINYINT NOT NULL COMMENT '0=模拟考试, 1=专项练习',
    exam_paper_id BIGINT COMMENT '试卷ID（模拟考试时使用）',
    total_score DECIMAL(5,2) DEFAULT 0.0 COMMENT '总分',
    total_time_spent INT DEFAULT 0 COMMENT '已用总时间（秒）',
    status TINYINT DEFAULT 0 COMMENT '0=进行中, 1=已完成',
    created_at DATETIME(3) DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
    updated_at DATETIME(3) DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='练习会话表';

-- 创建索引
CREATE INDEX idx_practice_sessions_user_id ON t_practice_sessions(user_id);
CREATE INDEX idx_practice_sessions_mode ON t_practice_sessions(mode);
CREATE INDEX idx_practice_sessions_exam_paper_id ON t_practice_sessions(exam_paper_id);
CREATE INDEX idx_practice_sessions_status ON t_practice_sessions(status);
CREATE INDEX idx_practice_sessions_created_at ON t_practice_sessions(created_at);

-- 注释
-- 练习会话表用于存储学生的练习会话信息
-- id: 会话ID
-- user_id: 学生ID（关联t_students表的id）
-- mode: 模式（0=模拟考试, 1=专项练习）
-- exam_paper_id: 试卷ID（模拟考试时使用，关联t_exam_papers表的id）
-- total_score: 总分
-- total_time_spent: 已用总时间（秒）
-- status: 状态（0=进行中, 1=已完成）
-- created_at: 创建时间
-- updated_at: 更新时间