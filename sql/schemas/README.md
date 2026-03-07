# 建表 SQL 脚本

此目录存放数据库表的建表 SQL 脚本。

## 文件命名规范

使用数字前缀表示执行顺序：
- `001_xxx.sql` - 第一个表
- `002_xxx.sql` - 第二个表
- 以此类推

## 当前表结构

根据项目模型，应包含以下表的建表脚本（所有表名以 `t_` 开头）：

1. `001_users.sql` - 用户表（教师/管理员）- 表名：`t_users`
2. `002_students.sql` - 学生用户表 - 表名：`t_students`
3. `004_questions.sql` - 试题表 - 表名：`t_questions`
4. `009_student_answers.sql` - 作答记录表 - 表名：`t_answer_records`
5. `010_exam_papers.sql` - 试卷表 - 表名：`t_exam_papers`
6. `011_paper_questions.sql` - 试卷题目关系表 - 表名：`t_paper_questions`
7. `012_practice_sessions.sql` - 练习会话表 - 表名：`t_practice_sessions`

## 执行顺序

请按照以下顺序执行SQL脚本，因为存在外键依赖关系：

1. `001_users.sql` - 用户表（教师/管理员）- `t_users`
2. `002_students.sql` - 学生用户表 - `t_students`
3. `004_questions.sql` - 试题表 - `t_questions`
4. `010_exam_papers.sql` - 试卷表 - `t_exam_papers`
5. `011_paper_questions.sql` - 试卷题目关系表 - `t_paper_questions`
6. `012_practice_sessions.sql` - 练习会话表 - `t_practice_sessions`
7. `009_student_answers.sql` - 作答记录表 - `t_answer_records`

## 说明

- 试题表（questions）使用 `content_json` 字段存储所有题型的详细内容，不再需要单独的题型详细表
- 题型信息通过 `question_type` 字段标识（1=模仿朗读, 2=信息获取, 3=信息转述及询问, 4=简短回答）
- 题目用途通过 `usage_type` 字段标识（1=未指定, 2=专项练习, 3=试卷）

