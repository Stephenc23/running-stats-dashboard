"""Application configuration."""
import os
from functools import lru_cache
from typing import Any, Optional

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.db_url import normalize_database_url, raw_database_url_from_env


class Settings(BaseSettings):
    """Application settings loaded from environment."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # App
    app_name: str = "Running Stats Dashboard API"
    debug: bool = False

    # Database (Render etc. give postgresql:// – we need postgresql+asyncpg://)
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/running_stats"

    database_echo: bool = False

    @model_validator(mode="before")
    @classmethod
    def resolve_database_url_from_env(cls, data: Any) -> Any:
        """DATABASE_EXTERNAL_URL wins over Render-linked DATABASE_URL."""
        if not isinstance(data, dict):
            return data
        env_url = raw_database_url_from_env()
        if env_url:
            data["database_url"] = env_url
        return data

    @field_validator("database_url")
    @classmethod
    def ensure_asyncpg(cls, v: str) -> str:
        return normalize_database_url(v)

    # Redis
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"

    # JWT
    secret_key: str = "change-me-in-production-use-long-random-string"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24  # 24 hours

    # Email for password resets. Off until both are set.
    brevo_api_key: str = ""
    email_from: str = ""
    brevo_api_url: str = "https://api.brevo.com/v3/smtp/email"
    # Where the links in emails lead
    frontend_url: str = "http://localhost:5173"

    # Garmin Connect Personal API (https://personal.connectapi.garmin.cn for accounts in China)
    garmin_api_base_url: str = "https://personal.connectapi.garmin.com"
    # Garmin refuses requests from cloud servers such as Render
    garmin_available: bool = "RENDER" not in os.environ

    # S3 / object storage (optional)
    s3_endpoint_url: Optional[str] = None
    s3_bucket: str = "running-stats-uploads"
    s3_region: str = "us-east-1"
    s3_access_key: Optional[str] = None
    s3_secret_key: Optional[str] = None
    use_s3: bool = False


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
