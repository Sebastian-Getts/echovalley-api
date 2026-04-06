# 启动模式功能实现总结

## 实现时间
2025-04-04

## 功能概述
为 echocalley-api 项目添加了两种启动模式：
- **start 模式**：仅启动服务，检查表是否存在（不存在则创建），不加载 mock 数据
- **init 模式**：启动服务 + 创建表 + 加载 mock 数据（默认模式）

## 修改的文件

### 1. run.py
**修改内容：**
- 添加了 `argparse` 命令行参数解析
- 新增 `--mode` 参数（可选值：start、init，默认为 init）
- 新增 `--host`、`--port`、`--no-reload` 参数
- 将启动模式通过环境变量 `STARTUP_MODE` 传递给应用
- 添加了详细的启动信息输出

**使用示例：**
```bash
python run.py --mode=start    # 仅启动
python run.py --mode=init     # 启动 + 初始化
python run.py                 # 默认使用 init 模式
```

### 2. app/main.py
**修改内容：**
- 修改 `startup_event()` 函数，读取 `STARTUP_MODE` 环境变量
- 根据 startup_mode 决定是否加载 mock 数据
- 将 `load_mock_data` 参数传递给 `init_db()` 函数

### 3. app/db/init_db.py
**修改内容：**
- 修改 `init_db()` 函数签名，添加 `load_mock_data` 参数（默认为 True）
- 优先使用 `load_mock_data` 参数，而不是 `settings.should_init_mock_data`
- 兼容旧的配置文件方式（`config.yaml` 中的 `init_mock_data`）
- 更新 `__main__` 部分，支持 `--no-mock` 参数

**使用示例：**
```bash
# 直接运行初始化脚本
python -m app.db.init_db           # 加载 mock 数据
python -m app.db.init_db --no-mock # 仅创建表
```

### 4. 新增文件

#### STARTUP_MODES.md
详细的启动模式使用说明文档，包括：
- 两种模式的详细说明
- 使用场景
- 命令示例
- Mock 数据说明
- 故障排除

#### test_startup_modes.py
简单的单元测试脚本，验证启动模式逻辑是否正确。

#### IMPLEMENTATION_SUMMARY.md（本文件）
实现总结文档。

## 功能特性

### 命令行参数支持
```bash
# 查看帮助
python run.py --help

# 仅启动服务
python run.py --mode=start

# 启动并初始化
python run.py --mode=init

# 自定义主机和端口
python run.py --host=127.0.0.1 --port=9000

# 禁用自动重载
python run.py --no-reload
```

### 环境变量传递
- `STARTUP_MODE` 环境变量由 run.py 设置
- app/main.py 读取该变量并传递给 init_db()

### 向后兼容
- 保留了 config.yaml 中的 `init_mock_data` 配置项
- 旧的配置方式仍然有效
- 默认行为不变（init 模式）

## 测试结果

### 语法检查
```bash
python3 -m py_compile run.py app/main.py app/db/init_db.py
# ✓ 语法检查通过
```

### 帮助信息
```bash
python run.py --help
# ✓ 帮助信息正确显示
```

### 单元测试
```bash
python test_startup_modes.py
# ✓ 所有测试通过
```

## 使用建议

### 开发环境
首次启动或需要重置数据时：
```bash
python run.py --mode=init
```

数据已存在，仅需要启动服务时：
```bash
python run.py --mode=start
```

### 生产环境
```bash
python run.py --mode=start --no-reload
```

## 注意事项

1. **数据库必须提前创建**
   ```sql
   CREATE DATABASE IF NOT EXISTS echovalley CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```

2. **MySQL 版本要求**
   - 需要 MySQL 8.0 或更高版本

3. **字符集要求**
   - 确保数据库使用 `utf8mb4` 字符集

4. **权限要求**
   - 数据库用户需要有 CREATE、INSERT、UPDATE、DELETE 权限

## 未来改进建议

1. 添加 `--reset` 选项，清空数据后重新初始化
2. 添加 `--check-only` 选项，仅检查数据库状态不启动服务
3. 添加数据库迁移版本管理
4. 添加数据备份和恢复功能

## 相关文档

- `STARTUP_MODES.md` - 启动模式使用说明
- `sql/README.md` - SQL 脚本说明
- `CONFIG_SETUP.md` - 配置文件设置说明
