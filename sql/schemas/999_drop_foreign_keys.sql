-- 删除所有外键约束的脚本
-- 此脚本用于移除数据库中所有现有的外键约束
-- 注意：本系统使用虚拟外键（通过注释说明），不使用实际的 FOREIGN KEY 约束

-- 设置字符集
SET NAMES utf8mb4;
SET CHARACTER SET utf8mb4;

-- 删除 t_answer_records 表的外键约束
ALTER TABLE t_answer_records DROP FOREIGN KEY IF EXISTS t_answer_records_ibfk_1;
ALTER TABLE t_answer_records DROP FOREIGN KEY IF EXISTS t_answer_records_ibfk_2;
ALTER TABLE t_answer_records DROP FOREIGN KEY IF EXISTS t_answer_records_ibfk_3;
ALTER TABLE t_answer_records DROP FOREIGN KEY IF EXISTS t_answer_records_ibfk_4;

-- 删除 t_paper_questions 表的外键约束
ALTER TABLE t_paper_questions DROP FOREIGN KEY IF EXISTS t_paper_questions_ibfk_1;
ALTER TABLE t_paper_questions DROP FOREIGN KEY IF EXISTS t_paper_questions_ibfk_2;
ALTER TABLE t_paper_questions DROP FOREIGN KEY IF EXISTS t_paper_questions_ibfk_3;

-- 删除 t_practice_sessions 表的外键约束
ALTER TABLE t_practice_sessions DROP FOREIGN KEY IF EXISTS t_practice_sessions_ibfk_1;
ALTER TABLE t_practice_sessions DROP FOREIGN KEY IF EXISTS t_practice_sessions_ibfk_2;

-- 删除 t_exam_papers 表的外键约束
ALTER TABLE t_exam_papers DROP FOREIGN KEY IF EXISTS t_exam_papers_ibfk_1;

-- 删除 t_questions 表的外键约束
ALTER TABLE t_questions DROP FOREIGN KEY IF EXISTS t_questions_ibfk_1;

-- 使用动态 SQL 删除所有可能的外键约束（适用于 MySQL 8.0+）
-- 注意：如果上面的静态删除失败，可以执行以下查询获取所有外键约束名称，然后手动删除
-- SELECT 
--     CONCAT('ALTER TABLE ', TABLE_NAME, ' DROP FOREIGN KEY ', CONSTRAINT_NAME, ';') AS drop_statement
-- FROM 
--     information_schema.KEY_COLUMN_USAGE
-- WHERE 
--     TABLE_SCHEMA = DATABASE()
--     AND REFERENCED_TABLE_NAME IS NOT NULL
--     AND CONSTRAINT_NAME != 'PRIMARY';

