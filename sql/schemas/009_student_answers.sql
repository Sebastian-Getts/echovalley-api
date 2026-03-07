-- 作答记录表
-- Table: t_answer_records
-- 存储学生的作答记录和成绩

CREATE TABLE IF NOT EXISTS t_answer_records (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '记录ID',
    session_id BIGINT NOT NULL COMMENT '会话ID',
    user_id BIGINT NOT NULL COMMENT '学生ID',
    question_id BIGINT NOT NULL COMMENT '题目ID',
    question_type TINYINT NOT NULL COMMENT '题型',
    answer_detail TEXT COMMENT '学生录音URL详情',
    score_detail TEXT COMMENT '得分详情',
    time_used INT COMMENT '用时（秒）',
    created_at DATETIME(3) DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
    updated_at DATETIME(3) DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='作答记录表';

-- 创建索引
CREATE INDEX idx_answer_records_session_id ON t_answer_records(session_id);
CREATE INDEX idx_answer_records_user_id ON t_answer_records(user_id);
CREATE INDEX idx_answer_records_question_id ON t_answer_records(question_id);
CREATE INDEX idx_answer_records_question_type ON t_answer_records(question_type);
CREATE INDEX idx_answer_records_session_question ON t_answer_records(session_id, question_id);
CREATE INDEX idx_answer_records_created_at ON t_answer_records(created_at);

-- 注释
-- 作答记录表用于存储学生的作答记录和成绩
-- id: 记录ID
-- session_id: 会话ID（关联t_practice_sessions表的id）
-- user_id: 学生ID（关联t_students表的id）
-- question_id: 题目ID（关联t_questions表的id）
-- question_type: 题型（1=模仿朗读, 2=信息获取, 3=信息转述及询问, 4=简短回答，关联t_question_types表的id）
-- answer_detail: 学生录音URL详情（JSON格式，包含音频URL等信息）
-- score_detail: 得分详情（JSON格式，包含得分、满分等信息）
-- time_used: 用时（秒）
-- created_at: 创建时间
-- updated_at: 更新时间
