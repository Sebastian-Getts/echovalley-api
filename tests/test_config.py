import pytest

from app.core.config import Settings


def test_database_url_is_redacted():
    settings = Settings(
        DATABASE_URL="mysql+pymysql://app:super-secret@db:3306/echovalley_dev"
    )

    assert "super-secret" not in settings.safe_database_url
    assert "***" in settings.safe_database_url


def test_development_accepts_only_development_resources():
    settings = Settings(
        APP_ENV="development",
        ENVIRONMENT="development",
        DATABASE_URL="mysql+pymysql://app:secret@db:3306/echovalley_dev",
        MINIO_BUCKET_NAME="echovalley-dev",
    )

    settings.validate_runtime("init")

    settings.DATABASE_URL = "mysql+pymysql://app:secret@db:3306/echovalley_prod"
    with pytest.raises(RuntimeError, match="must end with '_dev'"):
        settings.validate_runtime("start")


def test_production_rejects_init_and_default_secrets():
    settings = Settings(
        APP_ENV="production",
        ENVIRONMENT="production",
        DEBUG=False,
        INIT_MOCK_DATA=False,
        DATABASE_URL="mysql+pymysql://app:secret@db:3306/echovalley_prod",
        MINIO_BUCKET_NAME="echovalley-prod",
    )

    with pytest.raises(RuntimeError) as exc_info:
        settings.validate_runtime("init")

    message = str(exc_info.value)
    assert "does not allow startup mode 'init'" in message
    assert "non-default SECRET_KEY" in message
    assert "non-default JWT_SECRET_KEY" in message
    assert "non-default ADMIN_PASSWORD" in message


def test_production_accepts_safe_runtime_configuration():
    settings = Settings(
        APP_ENV="production",
        ENVIRONMENT="production",
        DEBUG=False,
        INIT_MOCK_DATA=False,
        SECRET_KEY="application-secret",
        JWT_SECRET_KEY="jwt-secret",
        ADMIN_PASSWORD="strong-admin-password",
        DATABASE_URL="mysql+pymysql://app:secret@db:3306/echovalley_prod",
        MINIO_BUCKET_NAME="echovalley-prod",
    )

    settings.validate_runtime("start")

