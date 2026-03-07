# TTS和MinIO配置说明

## 功能说明

题目管理功能现在支持自动语音生成：
- 编辑题目时，如果文本内容有改动，系统会自动调用阿里云TTS生成语音
- 生成的语音文件会自动上传到MinIO存储
- 语音文件的URL会自动更新到题目的`content_json`中的`audio_url`字段

## 配置步骤

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

新增的依赖包：
- `minio==7.2.0` - MinIO客户端
- `websocket-client==1.6.4` - WebSocket客户端（用于TTS）
- `requests` - 用于通过 OpenAPI 获取阿里云 NLS Token

### 2. 配置阿里云TTS（使用 AccessKey 自动刷新 Token）

在 `config.yaml` 的 `aliyun_tts` 节配置 **AccessKey ID** 和 **AccessKey Secret**，服务会通过 [阿里云 OpenAPI](https://help.aliyun.com/zh/isi/getting-started/use-http-or-https-to-obtain-an-access-token) 自动获取并刷新 Token，无需手动维护 Token。

在 `config.yaml` 中配置：

```yaml
aliyun_tts:
  url: "wss://nls-gateway-cn-shanghai.aliyuncs.com/ws/v1"
  appkey: "your_appkey_here"
  access_key_id: "your_access_key_id"
  access_key_secret: "your_access_key_secret"
  region_id: "cn-shanghai"
  voice: "xiaoyun"
  format: "mp3"
  sample_rate: 16000
  # 发音与语速（可选）
  speech_rate: 0    # 语速：-500~500，0 为正常
  pitch_rate: 0     # 语调：-500~500，0 为正常
  volume: 50        # 音量：0~100
  ssl_verify: true  # 本地 SSL 问题可设为 false，生产环境建议 true
```

**发音人与语速（可修改）：**
- **ALIYUN_TTS_VOICE**：发音人/音色，如 `xiaoyun`（小云）、`xiaogang`（小刚）、`ruoxi`（若兮）等。
- **ALIYUN_TTS_SPEECH_RATE**：语速，取值范围 -500~500，0 为正常语速，正值加快、负值减慢（约对应 0.5~2.0 倍速），默认 0。
- **ALIYUN_TTS_PITCH_RATE**：语调/音高，取值范围 -500~500，0 为正常，默认 0。
- **ALIYUN_TTS_VOLUME**：音量，取值范围 0~100，默认 50。

**重要：修改 config.yaml 后必须重启 API 服务**，配置才会生效（进程启动时加载一次）。  
**如何确认发音人已生效**：在 `config.yaml` 的 `app.debug` 设为 `true` 后重启，每次语音合成时终端会打印 `[TTS] synthesize: voice='xxx', ...`，可据此确认当前使用的发音人。确认无误后可将 `debug` 改回 `false`。

**获取 AppKey 和 AccessKey：**
1. 登录智能语音交互控制台：https://nls-portal.console.aliyun.com/applist ，创建项目得到 **Appkey**。
2. 在 [RAM 访问控制台](https://ram.console.aliyun.com/manage/ak) 创建 **AccessKey**，得到 **AccessKey ID** 和 **AccessKey Secret**（需与创建 Appkey 的账号一致，或为该账号下的 RAM 用户并已授权 AliyunNLSFullAccess）。
3. 无需再手动获取 Token，服务会在调用 TTS 时自动获取并在过期前刷新。

**支持的音色：**
- `xiaoyun` - 标准女声（默认）
- `xiaogang` - 标准男声
- `ruoxi` - 温柔女声
- 更多音色请参考：https://help.aliyun.com/zh/isi/developer-reference/overview-of-speech-synthesis

**支持的音频格式：**
- `pcm` - PCM格式
- `wav` - WAV格式
- `mp3` - MP3格式（推荐）

**支持的采样率：**
- `8000` - 8kHz
- `16000` - 16kHz（默认，推荐）
- `24000` - 24kHz
- `48000` - 48kHz

### 3. 配置MinIO

在 `config.yaml` 的 `minio` 节配置：

```yaml
minio:
  endpoint: "localhost:9000"
  access_key: "admin"
  secret_key: "12345678"
  secure: false
  bucket_name: "echovalley"
  region: "us-east-1"
```

**启动MinIO：**
```bash
MINIO_ROOT_USER=admin MINIO_ROOT_PASSWORD=12345678 minio server ~/minio-data --console-address ":9001"
```

**MinIO 配置说明：**
- `endpoint` - MinIO 服务地址（默认：localhost:9000）
- `access_key` - 访问密钥（默认：admin）
- `secret_key` - 密钥（默认：12345678）
- `secure` - 是否使用 HTTPS（默认：false）
- `bucket_name` - 存储桶名称（默认：echovalley）
- `region` - 区域（默认：us-east-1）

系统会自动创建存储桶（如果不存在）。

### 4. 使用说明

#### 编辑题目

1. 在题目管理页面，点击"编辑"按钮
2. 修改题目的文本内容
3. 点击"保存"
4. 系统会自动检测文本变化：
   - 如果文本有变化，会自动调用TTS生成语音
   - 语音文件会上传到MinIO
   - `audio_url`字段会自动更新

#### 支持的题型

- **模仿朗读**：为`content`字段生成语音
- **听选信息**：为每个对话的`text.content`和每个问题的`content`生成语音
- **回答问题**：为短文的`text.content`和每个问题的`content`生成语音
- **短文复述及提问**：为每个问题的`content`生成语音

#### 语音文件存储路径

语音文件存储在MinIO中的路径格式：
```
questions/{question_id}/audio_{index}.{format}
```

例如：
- `questions/1/audio_0.mp3`
- `questions/1/audio_1.mp3`

## 故障排除

### TTS生成失败

1. 检查 `config.yaml` 中 `aliyun_tts` 的 `appkey`、`access_key_id`、`access_key_secret` 是否正确（AccessKey 需与 Appkey 同账号）。
2. 若使用 RAM 用户，请确认已授予 **AliyunNLSFullAccess** 权限。
3. 检查文本长度是否超过300字符。
4. 查看后端日志中的错误信息（Token 由服务自动获取，一般无需关心过期）。

### MinIO上传失败

1. 检查MinIO服务是否正在运行
2. 检查 `config.yaml` 中的 MinIO 配置是否正确
3. 检查MinIO的访问密钥和密钥是否正确
4. 检查网络连接是否正常

### 文本变化检测不工作

1. 确保在编辑时传递了完整的`content_json`
2. 检查后端日志，查看是否有错误信息
3. 确保文本内容确实发生了变化

## 注意事项

1. **Token有效期**：阿里云TTS的Token有有效期限制，需要定期更新
2. **文本长度限制**：单次TTS调用最多支持300字符
3. **并发限制**：注意阿里云TTS的并发限制，避免过多并发请求
4. **存储空间**：注意MinIO的存储空间，定期清理不需要的语音文件
5. **网络连接**：TTS服务需要网络连接，确保服务器可以访问阿里云服务

## API说明

### TTS服务

位置：`app/services/tts_service.py`

主要方法：
- `synthesize(text, voice, audio_format, sample_rate)` - 生成语音

### 存储服务

位置：`app/services/storage_service.py`

主要方法：
- `upload_file(file_data, object_name, content_type)` - 上传文件
- `delete_file(object_name)` - 删除文件
- `generate_presigned_url(object_name, expires)` - 生成预签名URL

### 题目服务

位置：`app/services/question_service.py`

更新方法会自动检测文本变化并生成语音。
