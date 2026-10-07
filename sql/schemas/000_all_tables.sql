-- 所有表的建表脚本（按顺序执行）
-- 此文件包含所有表的创建语句，可以一次性执行
-- 注意：请确保已创建数据库 echovalley

-- 设置字符集
SET NAMES utf8mb4;
SET CHARACTER SET utf8mb4;

-- 1. 用户表
SOURCE 001_users.sql;

-- 2. 学生表
SOURCE 002_students.sql;

-- 3. 题型配置表
SOURCE 003_question_types.sql;

-- 4. 试题主表
SOURCE 004_questions.sql;

-- 5. 试卷表
SOURCE 010_exam_papers.sql;

-- 5.1 试卷表 - 分类字段扩展（在 010 之后执行）
SOURCE 014_add_exam_paper_category.sql;

-- 6. 试卷题目关系表
SOURCE 011_paper_questions.sql;

-- 7. 练习会话表
SOURCE 012_practice_sessions.sql;

-- 7.1 练习会话表 - 评分字段扩展（在 012 之后执行，依赖基础表存在）
SOURCE 013_add_grading_fields.sql;

-- 8. 作答记录表
SOURCE 009_student_answers.sql;

-- 注意：
-- 1. 如果使用命令行执行，请按顺序执行各个SQL文件
-- 2. 如果使用MySQL Workbench等工具，可以逐个执行
-- 3. 执行顺序很重要，因为存在虚拟外键依赖关系（所有外键关系通过注释说明，不使用实际的FOREIGN KEY约束）
]