# SQL Schema and Mock Data

本目录包含数据库表结构定义和模拟数据。

## 目录结构

- `schemas/` - 数据库表结构定义
  - `000_all_tables.sql` - 所有表的索引文件
  - `001_users.sql` - 用户表（教师/管理员）
  - `002_students.sql` - 学生表
  - `003_question_types.sql` - 题型配置表
  - `004_questions.sql` - 试题表
  - `009_student_answers.sql` - 作答记录表
  - `010_exam_papers.sql` - 试卷表
  - `011_paper_questions.sql` - 试卷题目关系表
  - `012_practice_sessions.sql` - 练习会话表
- `mock_data.sql` - 模拟数据（开发测试用）

## 数据库配置

项目使用 `config.yaml` 配置数据库。在 `config.yaml` 中设置：

```yaml
database:
  url: "mysql+pymysql://user:password@host:port/database?charset=utf8mb4"
```

详见 [CONFIG_SETUP.md](../CONFIG_SETUP.md)。

## 初始化数据库

### 1. 创建数据库

```sql
CREATE DATABASE IF NOT EXISTS echovalley CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 2. 自动初始化（推荐）

项目启动时会自动：
1. 创建所有表结构（如果不存在）
2. 执行 schema SQL 文件
3. 插入模拟数据（如果数据不存在）

### 3. 手动初始化

如果需要手动初始化：

```bash
# 执行表结构
mysql -u root -p echovalley < sql/schemas/001_users.sql
mysql -u root -p echovalley < sql/schemas/002_students.sql
mysql -u root -p echovalley < sql/schemas/003_question_types.sql
# ... 其他表

# 插入模拟数据
mysql -u root -p echovalley < sql/mock_data.sql
```

## 模拟数据说明

`mock_data.sql` 包含以下模拟数据：

### 用户账号（教师/管理员）
- `admin` / `1004` - 超级管理员
- `Erin` / `1004` - 普通教师

### 学生账号
- 学号: `2024001` ~ `2024012` - 测试学生
- 学号: `erin` - 小程序测试账号
- 密码: `1004`（所有学生账号）

### 题型配置
- 模仿朗读
- 听选信息
- 回答问题
- 短文复述及提问

### 题目数据
- 18 道练习题（涵盖4种题型）
- 4 套考试试卷

## 注意事项

1. **密码哈希**: 模拟数据中的密码使用占位符，在代码执行时会自动替换为正确的 bcrypt 哈希值
2. **数据去重**: 使用 `INSERT IGNORE` 语句，避免重复插入数据
3. **字符集**: 确保数据库使用 `utf8mb4` 字符集以支持中文和 emoji
4. **MySQL 版本**: 需要 MySQL 8.0 及以上版本

## 开发环境设置

1. 确保本地 MySQL 服务运行
2. 创建数据库 `echovalley`
3. 配置 `config.yaml` 中的数据库连接信息（如需要）
4. 启动项目，数据会自动初始化
