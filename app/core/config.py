"""Application configuration with explicit development/production profiles.

Precedence (highest first): process environment, environment-specific dotenv,
base dotenv, environment YAML, base YAML, legacy config.yaml, defaults.
"""
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml
from dotenv import dotenv_values
from pydantic import BaseModel, field_validator
from sqlalchemy.engine import make_url


PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
SUPPORTED_ENVIRONMENTS = {"development", "production", "testing"}


def _load_yaml(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as file:
        return yaml.safe_load(file) or {}


def _deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    result = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def _dotenv(path: Path) -> Dict[str, str]:
    if not path.exists():
        return {}
    return {
        key: value
        for key, value in dotenv_values(path).items()
        if value is not None
    }


def _resolve_app_env(base_dotenv: Dict[str, str]) -> str:
    app_env = os.environ.get("APP_ENV") or base_dotenv.get("APP_ENV") or "development"
    app_env = app_env.strip().lower()
    if app_env not in SUPPORTED_ENVIRONMENTS:
        choices = ", ".join(sorted(SUPPORTED_ENVIRONMENTS))
        raise ValueError(f"Unsupported APP_ENV '{app_env}'. Expected one of: {choices}")
    return app_env


def _load_yaml_config(app_env: str) -> Dict[str, Any]:
    """Load legacy configuration first, then the selected profile."""
    raw: Dict[str, Any] = {}
    for path in (
        PROJECT_ROOT / "config.yaml",
        PROJECT_ROOT / "config" / "base.yaml",
        PROJECT_ROOT / "config" / f"{app_env}.yaml",
    ):
        raw = _deep_merge(raw, _load_yaml(path))
    return raw


def _flatten_for_settings(raw: Dict[str, Any]) -> Dict[str, Any]:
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
            "public_endpoint": "MINIO_PUBLIC_ENDPOINT",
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
    APP_ENV: str = "development"
    APP_NAME: str = "EchoValley API"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    ENVIRONMENT: str = "development"
    INIT_MOCK_DATA: bool = True

    DATABASE_URL: str = "mysql+pymysql://root:password@localhost:3306/echovalley_dev?charset=utf8mb4"

    JWT_SECRET_KEY: str = "dev-jwt-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    CORS_ORIGINS: Optional[List[str]] = None
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = "admin123"

    TTS_PROVIDER: str = "minimax"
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

    MINIO_ENDPOINT: str = "127.0.0.1:19000"
    # Host used in URLs returned to browsers / WeChat. Keep empty for local
    # development, where MINIO_ENDPOINT is also reachable by the client.
    MINIO_PUBLIC_ENDPOINT: str = ""
    MINIO_ACCESS_KEY: str = ""
    MINIO_SECRET_KEY: str = ""
    MINIO_SECURE: bool = False
    MINIO_BUCKET_NAME: str = "echovalley-dev"
    MINIO_REGION: str = "us-east-1"

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Any) -> List[str]:
        if value is None:
            return []
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return []

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"

    @property
    def should_init_mock_data(self) -> bool:
        return not self.is_production and self.INIT_MOCK_DATA

    @property
    def database_name(self) -> str:
        try:
            return make_url(self.DATABASE_URL).database or ""
        except Exception:
            return ""

    @property
    def safe_database_url(self) -> str:
        try:
            return make_url(self.DATABASE_URL).render_as_string(hide_password=True)
        except Exception:
            return "<invalid DATABASE_URL>"

    def validate_runtime(self, startup_mode: str = "start") -> None:
        """Fail fast when an environment points at the wrong resource set."""
        errors: List[str] = []
        database_name = self.database_name.lower()
        bucket_name = self.MINIO_BUCKET_NAME.lower()

        if self.is_production:
            if startup_mode == "init":
                errors.append("production does not allow startup mode 'init'")
            if self.DEBUG:
                errors.append("production requires DEBUG=false")
            if self.INIT_MOCK_DATA:
                errors.append("production requires INIT_MOCK_DATA=false")
            if not database_name.endswith("_prod"):
                errors.append("production database name must end with '_prod'")
            if not bucket_name.endswith("-prod"):
                errors.append("production MinIO bucket name must end with '-prod'")
            if self.SECRET_KEY == "dev-secret-key-change-in-production":
                errors.append("production requires a non-default SECRET_KEY")
            if self.JWT_SECRET_KEY == "dev-jwt-secret-key-change-in-production":
                errors.append("production requires a non-default JWT_SECRET_KEY")
            if self.ADMIN_PASSWORD == "admin123":
                errors.append("production requires a non-default ADMIN_PASSWORD")
        elif self.APP_ENV == "development":
            if not database_name.endswith("_dev"):
                errors.append("development database name must end with '_dev'")
            if not bucket_name.endswith("-dev"):
                errors.append("development MinIO bucket name must end with '-dev'")

        if errors:
            formatted = "\n - ".join(errors)
            raise RuntimeError(f"Unsafe runtime configuration:\n - {formatted}")

    model_config = {"extra": "ignore"}


def _create_settings() -> Settings:
    base_dotenv = _dotenv(PROJECT_ROOT / ".env")
    app_env = _resolve_app_env(base_dotenv)
    profile_dotenv = _dotenv(PROJECT_ROOT / f".env.{app_env}")

    values = _flatten_for_settings(_load_yaml_config(app_env))
    values.setdefault("ENVIRONMENT", app_env)
    values["APP_ENV"] = app_env

    field_names = Settings.model_fields.keys()
    for source in (base_dotenv, profile_dotenv, os.environ):
        for field_name in field_names:
            if field_name in source:
                values[field_name] = source[field_name]

    values["APP_ENV"] = app_env
    values["ENVIRONMENT"] = app_env
    return Settings(**values)


settings = _create_settings()
