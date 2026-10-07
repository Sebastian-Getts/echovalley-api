-- 试卷分类：扩展 t_exam_papers
-- Table: t_exam_papers
-- 增加 category 字段，取代小程序端写死的三个分类
--
-- 关联常量：app/core/constants.py (PAPER_CATEGORIES)

-- 分类：unit_test=单元测试, stage_test=阶段测试, mock_exam=综合模拟
ALTER TABLE t_exam_papers
    ADD COLUMN category VARCHAR(32) NULL
        COMMENT '分类：unit_test=单元测试;stage_test=阶段测试;mock_exam=综合模拟';

CREATE INDEX idx_exam_papers_category ON t_exam_papers(category);

-- 为历史数据补默认分类，避免小程序分类列表为空。
-- 已停用的旧试卷统一归到综合模拟，管理员可后续在后台调整。
UPDATE t_exam_papers SET category = 'mock_exam' WHERE category IS NULL;

-- 注释
-- category: 试卷分类；小程序 /miniprogram/exam/categories 按此聚合真实数量
--           admin 创建/编辑试卷时可选择