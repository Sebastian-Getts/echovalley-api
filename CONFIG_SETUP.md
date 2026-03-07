# 配置文件说明

本项目使用 **config.yaml** 作为唯一配置来源，不再使用 `.env` 文件。

## 快速开始

1. 复制配置模板为 `config.yaml`：

```bash
cp config.yaml.example config.yaml
```

2. 根据环境修改 `config.yaml` 中的配置项。

## 配置结构

### 应用基础配置 (app)

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| name | 应用名称 | EchoValley API |
| version | 版本号 | 0.1.0 |
| debug | 调试模式 | true |
| secret_key | 应用密钥（生产环境必须修改） | dev-secret-key... |
| environment | 环境：development, production, testing | development |
| init_mock_data | 是否初始化 Mock 数据 | true |

### 数据库 (database)

| 配置项 | 说明 |
|--------|------|
| url | MySQL 连接串，格式: `mysql+pymysql://user:password@host:port/database?charset=utf8mb4` |

### JWT (jwt)

| 配置项 | 说明 |
|--------|------|
| secret_key | JWT 签名密钥（生产环境必须修改） |
| algorithm | 签名算法 | HS256 |
| access_token_expire_minutes | Token 过期时间（分钟） | 30 |

### CORS (cors)

| 配置项 | 说明 |
|--------|------|
| origins | 允许的跨域来源列表，留空则允许所有 |

### 阿里云 TTS (aliyun_tts)

参考 [阿里云 TTS 文档](https://help.aliyun.com/zh/isi/getting-started/start-here)

| 配置项 | 说明 |
|--------|------|
| appkey | 控制台创建项目得到的 Appkey |
| access_key_id | 阿里云 AccessKey ID |
| access_key_secret | 阿里云 AccessKey Secret |
| voice | 发音人/音色 | Abby |
| format | 音频格式：pcm, wav, mp3 | wav |

### MinIO (minio)

| 配置项 | 说明 |
|--------|------|
| endpoint | MinIO 服务地址 |
| access_key | 访问密钥 |
| secret_key | 秘密密钥 |
| bucket_name | 存储桶名称 | echovalley |

## 环境示例

### 开发环境

```yaml
app:
  environment: "development"
  debug: true
  init_mock_data: true
```

### 生产环境

```yaml
app:
  environment: "production"
  debug: false
  init_mock_data: false
```

生产环境还需修改：
- `app.secret_key`
- `jwt.secret_key`
- `database.url`
- `cors.origins` 限制为实际域名

## 注意事项

1. **config.yaml 包含敏感信息**，已加入 .gitignore，不要提交到版本库。
2. **修改配置后需重启服务**，配置在进程启动时加载。
3. **密码中的特殊字符**：数据库密码若含 `+`、`@`、`#` 等需 URL 编码（如 `+` → `%2B`）。
