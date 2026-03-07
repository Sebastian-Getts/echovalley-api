# EchoValley API 文档

## 概述

EchoValley API 为管理平台和微信小程序提供后端服务。API 使用 FastAPI 框架构建，支持 RESTful 接口。

## 基础信息

- **Base URL**: `http://localhost:8000/api/v1`
- **API 文档**: `http://localhost:8000/docs` (Swagger UI)
- **ReDoc 文档**: `http://localhost:8000/redoc`

## 认证

### 管理平台认证

管理平台使用 JWT Bearer Token 认证：

1. 登录获取 token: `POST /api/v1/auth/login`
2. 在请求头中添加: `Authorization: Bearer <token>`

### 小程序认证

小程序使用简单的学生登录接口，返回简单的 token。

## 接口列表

### 1. 认证接口 (Authentication)

#### 管理平台登录
```
POST /api/v1/auth/login
Content-Type: application/x-www-form-urlencoded

username=admin&password=admin123
```

响应:
```json
{
  "access_token": "eyJ...",
  "token_type": "bearer"
}
```

#### 获取当前用户信息
```
GET /api/v1/auth/me
Authorization: Bearer <token>
```

### 2. 小程序接口 (MiniProgram)

#### 学生登录
```
POST /api/v1/miniprogram/login
Content-Type: application/json

{
  "username": "erin",
  "password": "1004"
}
```

响应:
```json
{
  "success": true,
  "message": "Login successful",
  "student_id": "erin",
  "name": "Erin",
  "token": "student_1"
}
```

#### 获取练习模块列表
```
GET /api/v1/miniprogram/practice/modules
```

响应:
```json
[
  {
    "id": 1,
    "title": "模仿朗读",
    "type_code": "imitation_reading",
    "count": 4
  },
  {
    "id": 2,
    "title": "听选信息",
    "type_code": "listening_selection",
    "count": 4
  }
]
```

#### 获取练习题目列表
```
GET /api/v1/miniprogram/practice/questions?question_type_id=1&difficulty=easy
```

参数:
- `question_type_id` (可选): 题型ID
- `difficulty` (可选): 难度 (easy/medium/hard)
- `skip` (可选): 跳过数量，默认0
- `limit` (可选): 返回数量，默认100

#### 获取考试题目列表
```
GET /api/v1/miniprogram/exam/questions?skip=0&limit=100
```

#### 获取题目详情
```
GET /api/v1/miniprogram/questions/{question_id}
```

### 3. 用户管理接口 (Users)

需要认证。

- `GET /api/v1/users/` - 获取用户列表
- `POST /api/v1/users/` - 创建用户
- `GET /api/v1/users/{user_id}` - 获取用户详情
- `PUT /api/v1/users/{user_id}` - 更新用户
- `DELETE /api/v1/users/{user_id}` - 删除用户

### 4. 学生管理接口 (Students)

需要认证。

- `GET /api/v1/students/` - 获取学生列表
  - 参数: `grade`, `class_name`, `is_active`, `skip`, `limit`
- `POST /api/v1/students/` - 创建学生
- `GET /api/v1/students/{student_id}` - 获取学生详情
- `PUT /api/v1/students/{student_id}` - 更新学生
- `DELETE /api/v1/students/{student_id}` - 删除学生

### 5. 题目管理接口 (Questions)

需要认证。

- `GET /api/v1/questions/` - 获取题目列表
  - 参数: `question_type_id`, `category`, `difficulty`, `is_active`, `skip`, `limit`
- `POST /api/v1/questions/` - 创建题目
- `GET /api/v1/questions/{question_id}` - 获取题目详情
- `PUT /api/v1/questions/{question_id}` - 更新题目
- `DELETE /api/v1/questions/{question_id}` - 删除题目

### 6. 题型管理接口 (Question Types)

需要认证。

- `GET /api/v1/question-types/` - 获取题型列表
  - 参数: `is_active`, `skip`, `limit`
- `POST /api/v1/question-types/` - 创建题型
- `GET /api/v1/question-types/{question_type_id}` - 获取题型详情
- `PUT /api/v1/question-types/{question_type_id}` - 更新题型
- `DELETE /api/v1/question-types/{question_type_id}` - 删除题型

## Mock 数据

系统启动时会自动初始化以下 mock 数据：

### 默认管理员账号
- 用户名: `admin`
- 密码: `admin123`

### 默认学生账号（用于小程序测试）
- 用户名: `erin`
- 密码: `1004`

### 题目类型
1. 模仿朗读 (imitation_reading)
2. 听选信息 (listening_selection)
3. 回答问题 (question_answering)
4. 短文复述及提问 (passage_retelling)

### 题目数据
- 14 道练习题目（涵盖所有题型）
- 4 道考试题目

### 学生数据
- 12 名测试学生（涵盖不同年级和班级）

## 数据模型

### Question (题目)
- `id`: 题目ID
- `title`: 题目标题
- `question_type_id`: 题型ID
- `category`: 类别 (practice/exam)
- `difficulty`: 难度 (easy/medium/hard)
- `is_active`: 是否启用
- `sort_order`: 排序
- `created_at`: 创建时间
- `updated_at`: 更新时间

### Student (学生)
- `id`: 学生ID
- `student_id`: 学号
- `name`: 姓名
- `grade`: 年级
- `class_name`: 班级
- `phone`: 手机号
- `is_active`: 是否激活
- `notes`: 备注

### QuestionType (题型)
- `id`: 题型ID
- `type_code`: 题型代码
- `type_name`: 题型名称
- `description`: 描述
- `score`: 分值
- `preface_text`: 前序文本
- `sort_order`: 排序
- `is_active`: 是否启用

## 错误响应

所有错误响应遵循以下格式：

```json
{
  "detail": "Error message"
}
```

常见 HTTP 状态码：
- `200`: 成功
- `201`: 创建成功
- `400`: 请求错误
- `401`: 未授权
- `403`: 禁止访问
- `404`: 资源不存在
- `500`: 服务器错误

## 开发说明

### 启动服务

```bash
python run.py
```

或使用 uvicorn:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 初始化数据库

数据库会在服务启动时自动初始化。如果需要手动初始化：

```bash
python -m app.db.init_db
```

### 配置文件

在项目根目录创建 `config.yaml`（可复制 `config.yaml.example` 为模板）：

```yaml
database:
  url: "mysql+pymysql://user:password@localhost/echovalley?charset=utf8mb4"
app:
  secret_key: "your-secret-key"
jwt:
  secret_key: "your-jwt-secret-key"
cors:
  origins:
    - "http://localhost:3000"
    - "http://localhost:8080"
```

## CORS 配置

默认情况下，API 允许所有来源的请求（开发环境）。生产环境请在 `config.yaml` 的 `cors.origins` 中配置实际域名。





