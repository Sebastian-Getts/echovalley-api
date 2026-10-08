# 部署后核对清单（您端每步执行后，把对应的"预期"行确认或贴出来给我）

## 用途

按照 `docs/DEPLOYMENT.md` §6 顺序执行。每完成一步，**把对应命令的输出贴在对话里**，
或对照"预期"行确认 ✅。我帮您解读日志、修复跑通过程中的报错。

## 0. 准备信息

请先把以下值填好（您端的实际情况，**不要**贴到 git 里）：

| 项 | 值 |
|---|---|
| ECS 公网 IP | |
| MariaDB root 密码 | |
| MinIO 控制台密码 | |
| 域名（将写入 nginx 和小程序） | |
| MinIO dev 桶名 | `echovalley-dev`（建议保留） |
| MinIO prod 桶名 | `echovalley-prod`（建议保留） |
| MariaDB dev 库名 | `echovalley_dev`（建议保留） |
| MariaDB prod 库名 | `echovalley_prod`（建议保留） |
| API dev 监听端口 | `8001`（建议保留） |
| API prod 监听端口 | `8002`（建议保留） |
| 微信小程序 AppID | |

## 1. MariaDB 准备

```bash
mysql -u root -p
```

预期：登录成功。贴 MySQL 版本那行（`@@version` 或 `SELECT VERSION();`）。

```sql
CREATE DATABASE echovalley_dev   DEFAULT CHARACTER SET utf8mb4;
CREATE DATABASE echovalley_prod  DEFAULT CHARACTER SET utf8mb4;
CREATE USER 'echovalley_dev'@'localhost' IDENTIFIED BY '<dev-password>';
CREATE USER 'echovalley_prod'@'localhost' IDENTIFIED BY '<prod-password>';
GRANT ALL ON echovalley_dev.*  TO 'echovalley_dev'@'localhost';
GRANT ALL ON echovalley_prod.* TO 'echovalley_prod'@'localhost';
FLUSH PRIVILEGES;
```

预期：`SHOW DATABASES;` 列出 `echovalley_dev` 和 `echovalley_prod`。

```sql
EXIT;
```

## 2. MinIO 准备

```bash
mc alias set local http://localhost:9000 <minio-admin> <minio-password>
mc mb --ignore-existing local/echovalley-dev
mc mb --ignore-existing local/echovalley-prod
mc ls local/
```

预期：`echovalley-dev` 和 `echovalley-prod` 都列出。

dev/prod 各创建独立 access/secret key：

```bash
# 选一下两个用户名：echovalley-dev-readonly 之类
mc admin user add local echovalley-dev <dev-access-key>
mc admin user add local echovalley-prod <prod-access-key>
```

把这两个用户分别只授权到对应 bucket，留作 `/etc/echovalley/api-*.env` 的 `MINIO_ACCESS_KEY/SECRET_KEY`。

## 3. 后端代码与 venv

```bash
mkdir -p /opt/echovalley
cd /opt/echovalley
git clone <repo-url> repo
cd /repo/echovalley-api
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

预期：`pip install` 全部成功，无编译失败。

## 4. env 文件

```bash
sudo mkdir -p /etc/echovalley
sudo cp repo/echovalley-api/docs/env-templates/api-dev.env.template  /etc/echovalley/api-dev.env
sudo cp repo/echovalley-api/docs/env-templates/api-prod.env.template /etc/echovalley/api-prod.env

# 编辑两个文件，把所有 REPLACE_ME 替换为真实值
sudo vi /etc/echovalley/api-dev.env
sudo vi /etc/echovalley/api-prod.env

sudo chmod 600 /etc/echovalley/api-*.env
```

预期：

- dev 文件里 `DATABASE_URL` 以 `echovalley_dev` 结尾，`MINIO_BUCKET_NAME=echovalley-dev`。
- prod 文件里 `DATABASE_URL` 以 `echovalley_prod` 结尾，`MINIO_BUCKET_NAME=echovalley-prod`。
- `SECRET_KEY` / `JWT_SECRET_KEY` / `ADMIN_PASSWORD` 在 dev / prod 不同。
- 文件权限 600。

## 5. 首次部署 prod 数据库

⚠️ 这步会修改生产数据库的 schema。先在 dev 上验证一下：

```bash
cd /opt/echovalley/repo/echovalley-api
APP_ENV=development .venv/bin/python run.py --mode=init --no-mock --host 127.0.0.1 --port 9999 --no-reload
```

跑几秒，看到 "Application startup complete." 后 `Ctrl+C` 停掉。

预期 banner：

```
EchoValley API 开发服务器
...
启动模式: init
监听地址: 127.0.0.1:9999
自动重载: 禁用
提示：将创建表结构但跳过 mock 数据（适合指向生产数据库结构而不加载种子）
```

如果 banner 显示 "EchoValley API 生产服务器" — 不对，**APP_ENV 没有切到 development**。

✅ MySQL database detected
Database connection verified; schema initialization skipped.

（在 startup_event 阶段会用 `init_db(load_mock_data=False)` 跑一遍 schema SQL；如果表都存在会跳过 CREATE。）

**之后才在 prod 上跑**：

```bash
APP_ENV=production .venv/bin/python run.py --mode=init --no-mock --host 127.0.0.1 --port 9998 --no-reload
```

预期：

- banner 显示 `EchoValley API 生产服务器`
- 没有 "production requires ..." 报错
- 创建了 8 张主表（如果之前没有）
- drift 检查 0 警告

确认后 `Ctrl+C`，**之后正式用 `--mode=start`** 启动（systemd unit 文件就是 --mode=start）。

⚠️ 也可以直接 `mysql -u echovalley_prod -p echovalley_prod < sql/schemas/000_all_tables.sql`，这是被 `DEPLOYMENT.md` §2.4 推荐的方式。

## 6. systemd units

```bash
sudo cp /opt/echovalley/repo/echovalley-api/docs/deployment/echovalley-api-dev.service  /etc/systemd/system/
sudo cp /opt/echovalley/repo/echovalley-api/docs/deployment/echovalley-api-prod.service /etc/systemd/system/

sudo systemctl daemon-reload

sudo systemctl enable --now echovalley-api-dev.service
sudo systemctl enable --now echovalley-api-prod.service

sudo systemctl status echovalley-api-dev.service --no-pager -l | head -30
sudo systemctl status echovalley-api-prod.service --no-pager -l | head -30
```

预期：两个服务 `active (running)`，banner 显示端口与预期一致。

journald 日志查看：

```bash
sudo journalctl -u echovalley-api-dev.service --since "5 min ago" -n 100
sudo journalctl -u echovalley-api-prod.service --since "5 min ago" -n 100
```

预期两个日志里**没有** "⚠ Schema drift detected"。

## 7. nginx

```bash
sudo cp /opt/echovalley/repo/echovalley-api/docs/deployment/echovalley-nginx.conf /etc/nginx/conf.d/echovalley.conf

# 替换 example.com 为实际域名（多处）
sudo sed -i 's/example.com/<your-domain>/g' /etc/nginx/conf.d/echovalley.conf

sudo nginx -t
sudo nginx -s reload
```

预期：`nginx -t` 输出 `syntax is ok`、`test is successful`。

## 8. TLS

```bash
# 下面两条命令需要根据实际使用的证书工具调整。
sudo cp /path/to/your-cert.crt /etc/nginx/ssl/<your-domain>.cert
sudo cp /path/to/your-cert.key /etc/nginx/ssl/<your-domain>.key
sudo chmod 600 /etc/nginx/ssl/<your-domain>.key

sudo nginx -t
sudo systemctl reload nginx
```

预期：HTTPS 访问 `https://<your-domain>/api/v1/...`（任一公开接口，例如 `/api/v1/health`）返回 200 或 401（鉴权报错），不是 502/503。

## 9. 管理后台正式 dist

```bash
cd /opt/echovalley/repo/echovalley-admin

# 替换 .env.production 里的 example.com
sed -i 's/example.com/<your-domain>/g' .env.production

# 安装依赖（如还没装）
npm ci

# 正式构建
npm run build
```

预期：构建成功，`dist/` 生成。

```bash
sudo mkdir -p /opt/echovalley/admin-dist
sudo rsync -av dist/ /opt/echovalley/admin-dist/
sudo chown -R nginx:nginx /opt/echovalley/admin-dist
```

预期：`/admin/` 浏览器访问能看到登录页。

## 10. 微信小程序

```bash
cd /opt/echovalley/repo/echovalley

# 替换 miniprogram/utils/api.ts 里的 example.com
sed -i 's/example.com/<your-domain>/g' miniprogram/utils/api.ts
```

预期：两个常量替换成实际域名。

⚠️ 微信公众平台后台（mp.weixin.qq.com）需要把 `<your-domain>` 加进「开发 → 服务器域名 → request 合法域名」。

微信开发者工具 → 工具 → 构建 npm → 编译 → 上传，版本选「开发版」先。

预期：开发版体验者能登录、看到真实分类、提交录音。

确认后再上传正式版。

## 12. 自检端到端

按 [DEVICE_ACCEPTANCE_CHECKLIST.md](/Users/sebastiangetts/Projects/mine/echovalley_related/DEVICE_ACCEPTANCE_CHECKLIST.md) 跑一遍 §4（考试主链路）和 §5（整卷评分）。

最关键的两条：

```
[ ] 同一份代码同时连 dev 和 prod 数据，确认试卷/学生答卷完全不互通
[ ] 小程序开发版访问 /api-dev，正式版访问 /api，微信开发者工具改 __apiBaseOverride
    临时切到 /api 也应该成功
```

---

## 把输出贴回来

最容易卡住的几个点，把输出贴给我：

| 卡住的位置 | 我帮您看 |
|---|---|
| `nginx -t` 报语法错 | 帮您修配置 |
| `systemctl status` 报 `failed` | 帮您看 journald |
| 后端启动报 `Unsafe runtime configuration` | 帮您比对 env vs 校验规则 |
| 出现 `Schema drift detected` | 看哪列缺失并跑对应 sql/schemas/*.sql |
| 浏览器 502 / 502 Bad Gateway | 看 nginx error.log |
| `mc mb` 看 Error | 看 MinIO bucket policy |
| 小程序登录 401 / 405 | 看 mp 后台合法域名 |

## 沙箱里已经验证过的事（您不需要重做）

- `pytest tests/`：**74 passed, 1 skipped**
- `vite build`：**OK**
- `mini lint`：**0 errors, 360 warnings**
- `init_db(load_mock_data=False)` 在 sqlite 上：8 张主表建好，0 mock 数据，drift 检查通过。
- `init_db(load_mock_data=True)` 在 sqlite 上：会**主动抛** `ValueError("SQLite detected, MySQL required for mock data")`，这是 mock 路径只在 MySQL 跑的设计（mock SQL 用 MySQL 语法）。
- `validate_runtime('init')` 在 APP_ENV=production 下会**主动拒绝**——prod 第一次建表必须直接走 SQL 文件，不能用 `--mode=init`，对应 `DEPLOYMENT.md` §2.4。