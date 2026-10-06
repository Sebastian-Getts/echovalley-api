# EchoValley API 环境隔离

服务通过 `APP_ENV` 选择运行环境：

```bash
APP_ENV=development  # 本地开发
APP_ENV=production   # 正式运行
APP_ENV=testing      # 自动化测试
```

配置加载优先级从高到低为：

1. 进程环境变量
2. `.env.<APP_ENV>`
3. `.env`
4. `config/<APP_ENV>.yaml`
5. `config/base.yaml`
6. 旧版 `config.yaml`
7. 代码默认值

敏感信息只放在未提交 Git 的 dotenv 文件或部署环境变量中。YAML
配置只保存非敏感默认值。

## 开发环境

开发资源必须使用隔离名称：

- MariaDB：`echovalley_dev`
- MinIO：`echovalley-dev`

本地通过 Workbench 转发远端端口：

```bash
workbench forward start --instance-id <instance-id> --region <region> --remote-port 3306 --local-port 13306
workbench forward start --instance-id <instance-id> --region <region> --remote-port 9000 --local-port 19000
```

当前 Workbench CLI 版本尚未实现端口转发，项目已配置专用 SSH
隧道作为替代：

```bash
./scripts/dev-tunnel.sh start
./scripts/dev-tunnel.sh status
./scripts/dev-tunnel.sh stop
```

`.env.development` 示例：

```env
APP_ENV=development
DATABASE_URL=mysql+pymysql://echovalley_dev:<password>@127.0.0.1:13306/echovalley_dev?charset=utf8mb4
MINIO_ENDPOINT=127.0.0.1:19000
MINIO_ACCESS_KEY=<development-access-key>
MINIO_SECRET_KEY=<development-secret-key>
MINIO_BUCKET_NAME=echovalley-dev
```

首次初始化和日常启动：

```bash
APP_ENV=development python run.py --mode=init
APP_ENV=development python run.py --mode=start
```

API 默认监听 `8001`，避免与本机已有的 `8000` 服务冲突。

## 生产环境

生产资源必须使用隔离名称：

- MariaDB：`echovalley_prod`
- MinIO：`echovalley-prod`

生产模式会拒绝以下配置：

- `--mode=init`
- `DEBUG=true`
- 启用 mock 数据
- 默认应用、JWT 或管理员密码
- 非 `_prod` 数据库
- 非 `-prod` bucket

生产启动命令：

```bash
APP_ENV=production python run.py --mode=start --no-reload
```
