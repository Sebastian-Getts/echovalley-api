-- 试卷表
-- Table: t_exam_papers
-- 存储试卷的基本信息和配置

CREATE TABLE IF NOT EXISTS t_exam_papers (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '试卷ID',
    name VARCHAR(100) NOT NULL COMMENT '试卷名称',
    description TEXT COMMENT '试卷描述',
    section_config JSON NOT NULL COMMENT '各题型配置（题数、分值）',
    time_limit INT DEFAULT 1200 COMMENT '时间限制（秒）',
    total_score INT DEFAULT 100 COMMENT '试卷总分',
    is_active BOOLEAN DEFAULT TRUE COMMENT '是否启用',
    created_by BIGINT COMMENT '创建者ID',
    created_at DATETIME(3) DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
    updated_at DATETIME(3) DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='试卷表';

-- 创建索引
CREATE INDEX idx_exam_papers_name ON t_exam_papers(name);
CREATE INDEX idx_exam_papers_is_active ON t_exam_papers(is_active);
CREATE INDEX idx_exam_papers_created_by ON t_exam_papers(created_by);
CREATE INDEX idx_exam_papers_created_at ON t_exam_papers(created_at);

-- 注释
-- 试卷表用于存储试卷的基本信息和配置
-- id: 试卷ID
-- name: 试卷名称
-- description: 试卷描述
-- section_config: 各题型配置（JSON格式，仅含题数；题型分值由 app/core/constants.py 全局常量决定）
--  示例格式: {"section1": {"count": 1}, "section2": {"count": 1}, "section3": {"count": 1}, "section4": {"count": 1}}
-- time_limit: 时间限制（秒），默认1200秒（20分钟）
-- total_score: 试卷总分，默认100分
-- is_active: 是否启用（是否对学生可见）
-- created_by: 创建者ID（关联t_users表的id）
-- created_at: 创建时间
-- updated_at: 更新时间

