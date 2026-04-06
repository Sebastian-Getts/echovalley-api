# EchoValley API 启动模式说明

本项目支持两种启动模式，可以根据需要选择合适的启动方式。

## 启动模式

### 模式一：仅启动服务（start）

```bash
python run.py --mode=start
```

**功能：**
- 启动 API 服务器
- 检查数据库表是否存在
- 如果表不存在，自动创建表结构
- **不加载** mock 数据

**适用场景：**
- 生产环境部署
- 数据已经存在，不需要重新初始化
- 快速启动服务，避免重复数据插入

### 模式二：启动并初始化数据（init）

```bash
python run.py --mode=init
# 或者
python run.py
```

**功能：**
- 启动 API 服务器
- 检查数据库表是否存在
- 如果表不存在，自动创建表结构
- **加载** mock 数据（测试用户、学生、题目等）

**适用场景：**
- 首次部署项目
- 开发环境初始化
- 需要重置测试数据

## 其他参数

### 自定义主机和端口

```bash
python run.py --host=127.0.0.1 --port=9000
```

### 禁用自动重载

```bash
python run.py --no-reload
```

即使在 DEBUG 模式下，也禁用文件自动重载功能。

## 使用示例

### 开发环境（首次启动）

```bash
# 创建数据库
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS echovalley CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

# 启动并初始化数据
python run.py --mode=init
```

### 生产环境

```bash
# 仅启动服务，不加载 mock 数据
python run.py --mode=start --no-reload
```

### 快速重启开发服务器

```bash
# 数据已存在，仅启动服务
python run.py --mode=start
```

## Mock 数据说明

使用 `--mode=init` 时会加载以下 mock 数据：

**管理员/教师账号：**
- 用户名：`admin`，密码：`1004`
- 用户名：`Erin`，密码：`1004`

**学生账号：**
- 学号：`2024001` ~ `2024012`，密码：`1004`
- 学号：`erin`，密码：`1004`

**测试数据：**
- 4 种题型配置
- 18 道练习题
- 4 套考试试卷

## 配置文件

数据库连接等配置在 `config.yaml` 文件中设置：

```yaml
database:
  url: "mysql+pymysql://root:password@localhost:3306/echovalley?charset=utf8mb4"

app:
  init_mock_data: true  # 仅在 --mode=init 时生效
```

## 注意事项

1. **数据库必须提前创建**：启动前需要先创建 `echovalley` 数据库
2. **MySQL 版本**：需要 MySQL 8.0 或更高版本
3. **字符集**：确保数据库使用 `utf8mb4` 字符集
4. **权限**：数据库用户需要有 CREATE、INSERT、UPDATE、DELETE 权限

## 故障排除

### 连接数据库失败

检查 `config.yaml` 中的数据库连接信息是否正确。

### 表已存在错误

这是正常的，程序会自动跳过已存在的表。

### Mock 数据重复

程序使用 `INSERT IGNORE` 和 `REPLACE INTO` 语句，不会产生重复数据。

## 命令参考

```bash
# 查看帮助信息
python run.py --help

# 仅启动服务
python run.py --mode=start

# 启动并初始化数据
python run.py --mode=init

# 自定义端口
python run.py --port=8080

# 禁用自动重载
python run.py --no-reload
```
