-- 整卷评分：扩展 t_practice_sessions
-- Table: t_practice_sessions
-- 增加评分状态、整卷评语、评分/发布时间、评分人字段
--
-- 关联设计文档：practice_question_flows_and_changes.md §6 整卷评分契约 v0.2
-- 关联常量：app/core/constants.py (GRADING_STATUS_*)

-- 评分状态：0=未评分 1=评分中 2=评分完成(未发布) 3=已发布 4=已撤回
ALTER TABLE t_practice_sessions
    ADD COLUMN grading_status TINYINT NOT NULL DEFAULT 0
        COMMENT '0=未评分;1=评分中;2=评分完成(未发布);3=已发布;4=已撤回',
    ADD COLUMN overall_feedback TEXT NULL
        COMMENT '整卷评语',
    ADD COLUMN graded_at DATETIME(3) NULL
        COMMENT '评分完成时间',
    ADD COLUMN released_at DATETIME(3) NULL
        COMMENT '发布时间',
    ADD COLUMN graded_by BIGINT NULL
        COMMENT '最后评分人 user_id';

-- 为评分状态添加索引，方便按试卷+评分状态筛选
CREATE INDEX idx_practice_sessions_grading_status
    ON t_practice_sessions(grading_status);

CREATE INDEX idx_practice_sessions_exam_paper_grading
    ON t_practice_sessions(exam_paper_id, grading_status);

-- 注释
-- grading_status: 评分状态；与 status（学生侧"是否交卷"）相互独立
-- overall_feedback: 整卷评语；仅评分完成/发布后对学生可见
-- graded_at: 评分完成（grading_status=2）时由服务端写入
-- released_at: 发布成绩（grading_status=3）时由服务端写入；撤回（4）时清空
-- graded_by: 最后一次评分/发布/撤回的教师 user_id