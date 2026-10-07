# 部署指南（单 ECS 多实例）

> 这份文档只描述"同一台 ECS 上 dev + prod 两套数据 + 两套 API 进程"的部署形态。
> 适用于只有一台阿里云实例的场景。集群化、K8s、HTTPS 证书申请等不展开。

## 0. 全景

```
一台 ECS
├─ MariaDB
│  ├─ echovalley_dev
│  └─ echovalley_prod
├─ MinIO
│  ├─ bucket echovalley-dev
│  └─ bucket echovalley-prod
├─ API dev  :8001 (APP_ENV=development)
├─ API prod :8002 (APP_ENV=production)
├─ Nginx（对外）
│  ├─ /api-dev/v1/* → 127.0.0.1:8001
│  ├─ /api/v1/*     → 127.0.0.1:8002
│  └─ /admin/*      → 后台 dist 静态目录
└─ 客户端
   ├─ 微信小程序：envVersion=release → /api；其他 → /api-dev
   ├─ 本地管理后台：vite .env.development → /api-dev
   └─ 线上管理后台：dist .env.production → /api
```

**核心理念**：页面代码不需要按环境分流。后台数据库所有差异都集中在 `DATABASE_URL` / `MINIO_*`。`
| 客户端       | 后端     |
|--------------|----------|
| 微信开发者工具 | dev 8001 |
| 体验版小程序  | dev 8001 |
| 正式版小程序  | prod 8002 |
| 本地后台      | dev 8001 |
| 线上后台      | prod 8002 |

---

## 1. 数据库 / MinIO 一次性准备

```bash
# MariaDB
mysql -u root -p -e "
  CREATE DATABASE echovalley_dev   DEFAULT CHARACTER SET utf8mb4;
  CREATE DATABASE echovalley_prod  DEFAULT CHARACTER SET utf8mb4;
  CREATE USER 'echovalley_dev'@'localhost' IDENTIFIED BY '...';
  CREATE USER 'echovalley_prod'@'localhost' IDENTIFIED BY '...';
  GRANT ALL ON echovalley_dev.*  TO 'echovalley_dev'@'localhost';
  GRANT ALL ON echovalley_prod.* TO 'echovalley_prod'@'localhost';
"

# MinIO
mc alias set local http://localhost:9000 admin 12345678

mc mb --ignore-existing local/echovalley-dev
mc mb --ignore-existing local/echovalley-prod
```

开发桶跟生产 bucket用不同的 access/secret key：参考 `minio.env` 生成 `mc admin user add` 一对密钥。

---

## 2. 后端部署

### 2.1 代码与虚拟环境

```bash
# 一次性
mkdir -p /opt/echovalley
git clone <repo-url> /opt/echovalley/repo
cd /opt/echovalley/repo/echovalley-api
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2.2 配置文件

`/etc/echovalley/api-dev.env` 和 `/etc/echovalley/api-prod.env` 分别给两个实例。模板在仓库里：

```
echovalley-api/docs/env-templates/
    api-dev.env.template    ← dev: echovalley_dev 数据库 + echovalley-dev bucket
    api-prod.env.template   ← 生产：占位密码由运维替换
```

**重要**：不要把真实密钥提交进仓库。`api-prod.env.template` 中的所有 `REPLACE_ME` 都是占位符。

### 2.3 Systemd units

仓库里提供了两份 unit 文件：

```
docs/deployment/echovalley-api-dev.service
docs/deployment/echovalley-api-prod.service
```

复制到部署主机：

```bash
cp docs/deployment/echovalley-api-dev.service  /etc/systemd/system/
cp docs/deployment/echovalley-api-prod.service /etc/systemd/system/

systemctl daemon-reload
systemctl enable --now echovalley-api-dev.service
systemctl enable --now echovalley-api-prod.service

systemctl status echovalley-api-dev.service
systemctl status echovalley-api-prod.service
```

dev 监听 8001，prod 监听 8002。`EnvironmentFile=` 会自动把 /etc/echovalley/api-*.env 拉进进程环境。

### 2.4 首次引导（仅 prod）

prod 的 `run.py --mode=start` 不会建表——因为 `settings.validate_runtime("init")` 显式拒了生产 init。

首次部署 prod 数据库时手工跑：

```bash
mysql -u echovalley_prod -p echovalley_prod < sql/schemas/000_all_tables.sql
# 加以后改的。
```

或者临时允许 init 启动一次：

```bash
# 临时把 unit 的 --mode=start 改为 init --no-mock
# 启动、建表、停下
# 改回 --mode=start
# 重新启动
```

建表后，`app/main.py` 启动钩里的 schema drift 检查会报告 `mode=init` 与 prod 的
桶名做向后兼容（检查后立即跳过 startup_log，无报错）。

### 2.5 检查启动日志

每次启动会在 stdout 打：

```
✓ MySQL database detected
Database connection verified; schema initialization skipped.
[Schema check] all tables and columns match the model
```

或者：

```
⚠ Schema drift detected: ...
  t_practice_sessions: missing columns grading_status
  Apply pending migrations to sql/schemas/ before serving traffic.
```

drift 异常会打表。启动仍会继续，但部分接口会返回 500。

---

## 3. Nginx 反代

/etc/nginx/conf.d/echovalley.conf：

```nginx
upstream echovalley_api_dev  { server 127.0.0.1:8001; }
upstream echovalley_api_prod { server 127.0.0.1:8002; }

server {
    listen 443 ssl http2;
    server_name example.com;

    # TLS 证书（Let's Encrypt 或阿里云证书）。
    ssl_certificate     /etc/nginx/ssl/example.com.crt;
    ssl_certificate_key /etc/nginx/ssl/example.com.key;

    # /admin 走后台 dist（构建后的静态文件）。
    root /opt/echovalley/admin-dist;
    location /admin/ {
        try_files $uri /admin/index.html;
    }

    # dev API 仅供开发/测试使用；生产小程序的 release 版本应走 /api
    location /api-dev/ {
        proxy_pass http://echovalley_api_dev/api/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        client_max_body_size 50m;
    }

    # 生产 API
    location /api/ {
        proxy_pass http://echovalley_api_prod/api/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        client_max_body_size 50m;
    }
```

---

## 4. 微信小程序

在 `miniprogram/utils/api.ts` ：

```ts
const PROD_API_BASE = 'https://example.com/api/v1'   // ← 替换为实际域名
const DEV_API_BASE  = 'https://example.com/api-dev/v1'

function pickApiBase() {
  // 调试时临时切换：wx.setStorageSync('__apiBaseOverride', '...')
  const o = wx.getStorageSync('__apiBaseOverride')
  if (typeof o === 'string' && o.trim()) return o.trim()

  const env = wx.getAccountInfoSync().miniProgram.envVersion
  return env === 'release' ? PROD_API_BASE : DEV_API_BASE
}
```

部署前：

1. 把 `PROD_API_BASE` 里的 `example.com` 替换为实际域名。
2. 微信公众平台 → 开发管理 → 开发设置：把 `example.com` 添加为 request 合法域名。
3. 上传生产代码，选择「正式版」。

开发工具 / 体验版自动走 `dev`；正式版上线 `wx.getAccountInfoSync().envVersion === 'release'` 走 `prod`。

---

## 5. 管理后台

### 5.1 本地开发

`echovalley-admin/.env.development` 指向 dev：

```env
VITE_API_BASE_URL=http://127.0.0.1:8001/api/v1
```

`npm run dev` 读这个。Vite 默认 `mode=development`。

### 5.2 正式构建与部署

`echovalley-admin/.env.production` 指向 prod：

```env
VITE_API_BASE_URL=https://example.com/api/v1
```

`npm run build` 读这个。Vite 默认 `mode=production`。

把 `dist/` 上传到 `/opt/echovalley/admin-dist/`（Nginx root 指向这里）。

### 5.3 同一份 dist 同时面向两种部署只适合“whitelist + path 区分”场景

不推荐。dev 后台与 prod 后台应分开：

```
https://example.com/admin-dev/  → dist-dev → /api-dev
https://example.com/admin/      → dist-prod → /api
```

两份 dist 独立构建、分开 URL，顶部加横幅“开发环境”提示避免误操作。

---

## 6. 初始化顺序回顾

首次部署顺序：

```bash
# 1. MariaDB 建库、建用户、授权
# 2. MinIO 创建 bucket、配 dev/prod 独立密钥
# 3. /etc/echovalley/api-{dev,prod}.env
# 5. scp /etc/systemd/system/echovalley-api-{dev,prod}.service
# 4. systemctl daemon-reload && systemctl enable --now .../start
# 6. prod 手工跑 sql/schemas/*.sql
# 7. nginx -t && systemctl reload nginx
# 8. 微信公众平台加请求合法域名
# 9. 替换 miniprogram/api.ts 中 example.com 为实际域名
# 10. npm run build 后上传 admin dist
```

---

## 7. 常见问题

**Q: dev 后台访问到了 prod 数据？**
检查 `.env.production` 与 `VITE_API_BASE_URL` 是否会 `npm run dev` 意外读入。vite
默认 dev 模式读 `.env.development`，**不会**读 `.env.production`，
不要手动覆盖。

**Q: 生产小程序登录返回 401？**
微信小程序发送的全部时问域名是否在微信公众平台「服务器域名」里
声明了。`/api-dev/*` 与 `/api/*` 都需要加。

**Q: schema drift 报 missing column，但迁移后依然报？**
检查是否两个实例都重启了。prod 8002 也要重启。