"""
Application configuration - 支持 config.yaml 和 .env 文件
优先级：环境变量 > .env 文件 > config.yaml > 默认值
"""
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml
from pydantic import BaseModel, field_validator
from dotenv import load_dotenv

# 加载 .env 文件
_load_env_path = Path(__file__).resolve().parent.parent.parent / ".env"
if _load_env_path.exists():
    load_dotenv(_load_env_path)


def _find_config_path() -> Path:
    """查找 config.yaml 路径：项目根目录"""
    # 从 app/core/config.py 向上找到项目根目录
    current = Path(__file__).resolve().parent  # app/core
    project_root = current.parent.parent  # echovalley-api
    config_path = project_root / "config.yaml"
    if not config_path.exists():
        example_path = project_root / "config.yaml.example"
        raise FileNotFoundError(
            f"配置文件 config.yaml 不存在。\n"
            f"请复制 config.yaml.example 为 config.yaml 并修改配置：\n"
            f"  cp config.yaml.example config.yaml\n"
            f"项目根目录: {project_root}"
        )
    return config_path


def _load_yaml_config() -> Dict[str, Any]:
    """从 YAML 文件加载配置"""
    config_path = _find_config_path()
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _flatten_for_settings(raw: Dict[str, Any]) -> Dict[str, Any]:
    """将嵌套 YAML 结构扁平化为 Settings 所需的字段名"""
    mapping = {
        "app": {
            "name": "APP_NAME",
            "version": "APP_VERSION",
            "debug": "DEBUG",
            "secret_key": "SECRET_KEY",
            "environment": "ENVIRONMENT",
            "init_mock_data": "INIT_MOCK_DATA",
        },
        "database": {"url": "DATABASE_URL"},
        "jwt": {
            "secret_key": "JWT_SECRET_KEY",
            "algorithm": "JWT_ALGORITHM",
            "access_token_expire_minutes": "JWT_ACCESS_TOKEN_EXPIRE_MINUTES",
        },
        "cors": {"origins": "CORS_ORIGINS"},
        "admin": {"username": "ADMIN_USERNAME", "password": "ADMIN_PASSWORD"},
        "tts": {"provider": "TTS_PROVIDER"},
        "aliyun_tts": {
            "url": "ALIYUN_TTS_URL",
            "appkey": "ALIYUN_TTS_APPKEY",
            "access_key_id": "ALIYUN_ACCESS_KEY_ID",
            "access_key_secret": "ALIYUN_ACCESS_KEY_SECRET",
            "region_id": "ALIYUN_TTS_REGION_ID",
            "voice": "ALIYUN_TTS_VOICE",
            "voice_preface": "ALIYUN_TTS_VOICE_PREFACE",
            "format": "ALIYUN_TTS_FORMAT",
            "sample_rate": "ALIYUN_TTS_SAMPLE_RATE",
            "speech_rate": "ALIYUN_TTS_SPEECH_RATE",
            "pitch_rate": "ALIYUN_TTS_PITCH_RATE",
            "volume": "ALIYUN_TTS_VOLUME",
            "ssl_verify": "ALIYUN_TTS_SSL_VERIFY",
        },
        "minimax_tts": {
            "api_key": "MINIMAX_API_KEY",
            "base_url": "MINIMAX_TTS_BASE_URL",
            "model": "MINIMAX_TTS_MODEL",
            "voice": "MINIMAX_TTS_VOICE",
            "voice_preface": "MINIMAX_TTS_VOICE_PREFACE",
            "speed": "MINIMAX_TTS_SPEED",
            "volume": "MINIMAX_TTS_VOLUME",
            "pitch": "MINIMAX_TTS_PITCH",
            "format": "MINIMAX_TTS_FORMAT",
            "sample_rate": "MINIMAX_TTS_SAMPLE_RATE",
        },
        "minio": {
            "endpoint": "MINIO_ENDPOINT",
            "access_key": "MINIO_ACCESS_KEY",
            "secret_key": "MINIO_SECRET_KEY",
            "secure": "MINIO_SECURE",
            "bucket_name": "MINIO_BUCKET_NAME",
            "region": "MINIO_REGION",
        },
    }
    result: Dict[str, Any] = {}
    for section, keys in mapping.items():
        section_data = raw.get(section) or {}
        for yaml_key, settings_key in keys.items():
            if yaml_key in section_data:
                result[settings_key] = section_data[yaml_key]
    return result


class Settings(BaseModel):
    """Application settings - 支持 config.yaml、.env 文件和环境变量"""

    # Application
    APP_NAME: str = "EchoValley API"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    ENVIRONMENT: str = "development"
    INIT_MOCK_DATA: bool = True

    # Database
    DATABASE_URL: str = "mysql+pymysql://root:password@localhost:3306/echovalley?charset=utf8mb4"

    # JWT
    JWT_SECRET_KEY: str = "dev-jwt-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # CORS
    CORS_ORIGINS: Optional[List[str]] = None

    # Admin
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = "admin123"

    # TTS Provider Selection: "minimax" or "aliyun"
    TTS_PROVIDER: str = "minimax"

    # Aliyun TTS
    ALIYUN_TTS_URL: str = "wss://nls-gateway-cn-shanghai.aliyuncs.com/ws/v1"
    ALIYUN_TTS_APPKEY: str = ""
    ALIYUN_ACCESS_KEY_ID: str = ""
    ALIYUN_ACCESS_KEY_SECRET: str = ""
    ALIYUN_TTS_REGION_ID: str = "cn-shanghai"
    ALIYUN_TTS_VOICE: str = "Abby"
    ALIYUN_TTS_VOICE_PREFACE: str = "Abby"
    ALIYUN_TTS_FORMAT: str = "wav"
    ALIYUN_TTS_SAMPLE_RATE: int = 16000
    ALIYUN_TTS_SPEECH_RATE: int = 0
    ALIYUN_TTS_PITCH_RATE: int = 0
    ALIYUN_TTS_VOLUME: int = 50
    ALIYUN_TTS_SSL_VERIFY: bool = False

    # MiniMax TTS
    MINIMAX_API_KEY: str = ""
    MINIMAX_TTS_BASE_URL: str = "https://api.minimaxi.com/v1/t2a_v2"
    MINIMAX_TTS_MODEL: str = "speech-2.8-hd"
    MINIMAX_TTS_VOICE: str = "female-tianmei"
    MINIMAX_TTS_VOICE_PREFACE: str = "female-tianmei"
    MINIMAX_TTS_SPEED: float = 1.0
    MINIMAX_TTS_VOLUME: float = 1.0
    MINIMAX_TTS_PITCH: int = 0
    MINIMAX_TTS_FORMAT: str = "mp3"
    MINIMAX_TTS_SAMPLE_RATE: int = 32000

    # MinIO
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "admin"
    MINIO_SECRET_KEY: str = "12345678"
    MINIO_SECURE: bool = False
    MINIO_BUCKET_NAME: str = "echovalley"
    MINIO_REGION: str = "us-east-1"

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: Any) -> List[str]:
        """Parse CORS origins from list or comma-separated string"""
        if v is None:
            return []
        if isinstance(v, list):
            return [str(x).strip() for x in v if str(x).strip()]
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return []

    @property
    def is_production(self) -> bool:
        """Check if running in production environment"""
        return self.ENVIRONMENT.lower() == "production"

    @property
    def should_init_mock_data(self) -> bool:
        """Determine if mock data should be initialized"""
        if self.is_production:
            return self.INIT_MOCK_DATA and self.DEBUG
        return self.INIT_MOCK_DATA

    model_config = {"extra": "ignore"}


def _create_settings() -> Settings:
    """从 config.yaml、环境变量和默认值创建 Settings 实例"""
    # 1. 从 config.yaml 加载配置
    raw = _load_yaml_config()
    flat = _flatten_for_settings(raw)

    # 2. 从环境变量覆盖（环境变量优先级更高）
    env_overrides = {}
    # TTS Provider
    if os.getenv("TTS_PROVIDER"):
        env_overrides["TTS_PROVIDER"] = os.getenv("TTS_PROVIDER")
    # MiniMax TTS 配置
    if os.getenv("MINIMAX_API_KEY"):
        env_overrides["MINIMAX_API_KEY"] = os.getenv("MINIMAX_API_KEY")
    if os.getenv("MINIMAX_TTS_BASE_URL"):
        env_overrides["MINIMAX_TTS_BASE_URL"] = os.getenv("MINIMAX_TTS_BASE_URL")
    if os.getenv("MINIMAX_TTS_MODEL"):
        env_overrides["MINIMAX_TTS_MODEL"] = os.getenv("MINIMAX_TTS_MODEL")
    if os.getenv("MINIMAX_TTS_VOICE"):
        env_overrides["MINIMAX_TTS_VOICE"] = os.getenv("MINIMAX_TTS_VOICE")
    if os.getenv("MINIMAX_TTS_VOICE_PREFACE"):
        env_overrides["MINIMAX_TTS_VOICE_PREFACE"] = os.getenv("MINIMAX_TTS_VOICE_PREFACE")
    if os.getenv("MINIMAX_TTS_SPEED"):
        env_overrides["MINIMAX_TTS_SPEED"] = float(os.getenv("MINIMAX_TTS_SPEED"))
    if os.getenv("MINIMAX_TTS_VOLUME"):
        env_overrides["MINIMAX_TTS_VOLUME"] = float(os.getenv("MINIMAX_TTS_VOLUME"))
    if os.getenv("MINIMAX_TTS_PITCH"):
        env_overrides["MINIMAX_TTS_PITCH"] = int(os.getenv("MINIMAX_TTS_PITCH"))
    if os.getenv("MINIMAX_TTS_FORMAT"):
        env_overrides["MINIMAX_TTS_FORMAT"] = os.getenv("MINIMAX_TTS_FORMAT")
    if os.getenv("MINIMAX_TTS_SAMPLE_RATE"):
        env_overrides["MINIMAX_TTS_SAMPLE_RATE"] = int(os.getenv("MINIMAX_TTS_SAMPLE_RATE"))

    # 3. 合并配置（环境变量覆盖 YAML 配置）
    flat.update(env_overrides)

    # 4. 创建 Settings 实例，未配置的键使用默认值
    return Settings(**flat)


settings = _create_settings()
