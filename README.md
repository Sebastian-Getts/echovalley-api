# EchoValley API

EchoValley 后台管理平台的后端 API 系统，用于教师登录、管理学生、管理试题等功能。

## 项目介绍

EchoValley 是一个面向中学生的英语听说练习小程序，此项目是其后台管理平台的后端 API，提供以下功能：

- 教师/管理员登录认证
- 学生信息管理（增删改查）
- 试题管理（听力、口语、阅读、写作等题型）
- JWT Token 认证

## 技术栈

- **Python 3.9+**
- **FastAPI** - 现代、快速的 Web 框架
- **SQLAlchemy** - ORM 数据库工具
- **Alembic** - 数据库迁移工具
- **Pydantic** - 数据验证
- **JWT** - 身份认证

## 项目结构

```
echovalley-api/
├── app/
│   ├── api/              # API 路由
│   │   └── v1/
│   │       ├── endpoints/ # 各个端点的实现
│   │       └── api.py     # API 路由器
│   ├── core/             # 核心配置
│   │   ├── config.py     # 应用配置
│   │   ├── database.py   # 数据库配置
│   │   └── security.py   # 安全相关（JWT、密码加密）
│   ├── models/           # 数据库模型
│   │   ├── user.py       # 用户模型
│   │   ├── student.py    # 学生模型
│   │   └── question.py   # 试题模型
│   ├── schemas/          # Pydantic schemas
│   ├── db/               # 数据库初始化
│   └── main.py           # 应用入口
├── alembic/              # 数据库迁移脚本
├── requirements.txt      # Python 依赖
├── pyproject.toml        # Poetry 配置
└── README.md

```

## 快速开始

### 1. 环境要求

- Python 3.9 或更高版本
- pip 或 poetry

### 2. 安装依赖

使用 pip:
```bash
pip install -r requirements.txt
```

或使用 poetry:
```bash
poetry install
```

### 3. 配置文件

复制 `config.yaml.example` 为 `config.yaml` 并修改配置：

```bash
cp config.yaml.example config.yaml
```

在 `config.yaml` 中配置以下内容（详见 [CONFIG_SETUP.md](CONFIG_SETUP.md)）：
- `app.secret_key`: 应用密钥（用于加密）
- `jwt.secret_key`: JWT 密钥
- `database.url`: 数据库连接 URL
- `admin.username` / `admin.password`: 默认管理员账号

### 4. 初始化数据库

数据库会在服务启动时自动初始化（包括创建表和初始化 mock 数据）。

如果需要手动初始化：

```bash
python -m app.db.init_db
```

### 5. 运行应用

```bash
# 使用 uvicorn
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 或直接运行
python -m app.main
```

### 6. 访问 API 文档

启动后访问：
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## API 端点

### 认证
- `POST /api/v1/auth/login` - 用户登录（管理平台）
- `GET /api/v1/auth/me` - 获取当前用户信息

### 小程序接口
- `POST /api/v1/miniprogram/login` - 学生登录（小程序）
- `GET /api/v1/miniprogram/practice/modules` - 获取练习模块列表
- `GET /api/v1/miniprogram/practice/questions` - 获取练习题目列表
- `GET /api/v1/miniprogram/exam/questions` - 获取考试题目列表
- `GET /api/v1/miniprogram/questions/{id}` - 获取题目详情

### 用户管理
- `GET /api/v1/users/` - 获取用户列表
- `POST /api/v1/users/` - 创建用户
- `GET /api/v1/users/{id}` - 获取用户详情
- `PUT /api/v1/users/{id}` - 更新用户
- `DELETE /api/v1/users/{id}` - 删除用户

### 学生管理
- `GET /api/v1/students/` - 获取学生列表（支持过滤：grade, class_name, is_active）
- `POST /api/v1/students/` - 创建学生
- `GET /api/v1/students/{id}` - 获取学生详情
- `PUT /api/v1/students/{id}` - 更新学生
- `DELETE /api/v1/students/{id}` - 删除学生

### 题目管理
- `GET /api/v1/questions/` - 获取题目列表（支持过滤：question_type_id, category, difficulty, is_active）
- `POST /api/v1/questions/` - 创建题目
- `GET /api/v1/questions/{id}` - 获取题目详情
- `PUT /api/v1/questions/{id}` - 更新题目
- `DELETE /api/v1/questions/{id}` - 删除题目

### 题型管理
- `GET /api/v1/question-types/` - 获取题型列表（支持过滤：is_active）
- `POST /api/v1/question-types/` - 创建题型
- `GET /api/v1/question-types/{id}` - 获取题型详情
- `PUT /api/v1/question-types/{id}` - 更新题型
- `DELETE /api/v1/question-types/{id}` - 删除题型

## Mock 数据

系统启动时会自动初始化以下 mock 数据：

- **默认管理员账号**: `admin` / `admin123`
- **默认学生账号（小程序测试）**: `erin` / `1004`
- **4 种题目类型**: 模仿朗读、听选信息、回答问题、短文复述及提问
- **18 道题目**: 14 道练习题目 + 4 道考试题目
- **13 名学生**: 涵盖不同年级和班级

详细 API 文档请参考 [API_DOCS.md](./API_DOCS.md)

## 数据库迁移

使用 Alembic 进行数据库迁移：

```bash
# 创建迁移
alembic revision --autogenerate -m "描述信息"

# 执行迁移
alembic upgrade head

# 回退迁移
alembic downgrade -1
```

## 开发

### 代码格式化

```bash
black app/
```

### 类型检查

```bash
mypy app/
```

### 运行测试

```bash
pytest
```

## 许可证

查看 LICENSE 文件
