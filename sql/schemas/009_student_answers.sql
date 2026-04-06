-- 作答记录表
-- Table: t_answer_records
-- 存储学生的作答记录和成绩

CREATE TABLE IF NOT EXISTS t_answer_records (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '记录ID',
    session_id BIGINT NOT NULL COMMENT '会话ID',
    user_id BIGINT NOT NULL COMMENT '学生ID',
    question_id BIGINT NOT NULL COMMENT '题目ID',
    question_type TINYINT NOT NULL COMMENT '题型',
    answer_detail TEXT COMMENT '学生录音详情(JSON数组)[{audio_url, duration}]',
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
-- answer_detail: 学生录音详情（JSON数组格式，按答题顺序存储每题的录音信息，如：[{audio_url: "URL", duration: 秒数}, ...]）
--    - 数组索引即子题顺序：index 0 = 第1题，index 1 = 第2题，以此类推
--    - 支持中途退出场景：未答的题不占数组位置（不填），只记录已提交的录音
--    - 示例（听选信息第1、2题已答，第3-6题未答）：[{"audio_url": "https://...", "duration": 45}, {"audio_url": "https://...", "duration": 38}]
--    - 模仿朗读只有1个元素，回答问题最多4个，短文复述最多2个
-- score_detail: 得分详情（JSON格式，包含得分、满分等信息）
-- time_used: 用时（秒）
-- created_at: 创建时间
-- updated_at: 更新时间
