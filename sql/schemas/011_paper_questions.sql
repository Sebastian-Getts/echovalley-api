-- 试卷题目关系表
-- Table: t_paper_questions
-- 存储试卷与题目的关联关系

CREATE TABLE IF NOT EXISTS t_paper_questions (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '关系ID',
    paper_id BIGINT NOT NULL COMMENT '试卷ID',
    question_id BIGINT NOT NULL COMMENT '题目ID',
    question_type TINYINT NOT NULL COMMENT '题型',
    section TINYINT NOT NULL COMMENT '试卷部分（1-4对应4种题型）',
    order_num INT NOT NULL COMMENT '在section中的顺序',
    max_score DECIMAL(5,2) NOT NULL COMMENT '该题分值',
    created_at DATETIME(3) DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
    updated_at DATETIME(3) DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='试卷题目关系表';

-- 创建索引
CREATE INDEX idx_paper_questions_paper_id ON t_paper_questions(paper_id);
CREATE INDEX idx_paper_questions_question_id ON t_paper_questions(question_id);
CREATE INDEX idx_paper_questions_section ON t_paper_questions(section);
CREATE INDEX idx_paper_questions_paper_section ON t_paper_questions(paper_id, section, order_num);

-- 注释
-- 试卷题目关系表用于存储试卷与题目的关联关系
-- id: 关系ID
-- paper_id: 试卷ID（关联t_exam_papers表的id）
-- question_id: 题目ID（关联t_questions表的id）
-- question_type: 题型（1=模仿朗读, 2=信息获取, 3=信息转述及询问, 4=简短回答，关联t_question_types表的id）
-- section: 试卷部分（1-4对应4种题型）
-- order_num: 在section中的顺序
-- max_score: 该题分值
-- created_at: 创建时间
-- updated_at: 更新时间

