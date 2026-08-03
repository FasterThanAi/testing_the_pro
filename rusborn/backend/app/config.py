"""
Central config. Every environment variable the platform uses is declared here.
Never hard-code model names, secrets, or endpoints in business logic — read them
from `settings` instead. See root .env.example for the full variable reference
and CREDENTIALS.md for where to obtain each one.
"""
from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # App
    env: str = "development"
    app_name: str = "Rusborn Training Platform"
    backend_url: str = "http://localhost:8000"
    frontend_url: str = "http://localhost:3000"

    # Database
    db_url: str = "postgresql+psycopg://rusborn:rusborn_dev_password@localhost:5432/rusborn"

    # Redis / Celery
    redis_url: str = "redis://localhost:6379/0"

    # Auth
    jwt_secret: str = "change-me-to-a-long-random-string"
    jwt_access_ttl_min: int = 30
    jwt_refresh_ttl_days: int = 14

    # Object storage
    s3_provider: str = "aws"
    s3_bucket: Optional[str] = None
    s3_region: Optional[str] = None
    s3_access_key_id: Optional[str] = None
    s3_secret_access_key: Optional[str] = None
    s3_endpoint_url: Optional[str] = None

    # LLM provider
    llm_provider: str = "anthropic"
    anthropic_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None

    # Model tiering — configured, never hard-coded (§2 of the Build Bible)
    scenario_model: Optional[str] = None
    mentor_model: Optional[str] = None
    eval_model: Optional[str] = None
    assessment_model: Optional[str] = None
    embedding_model: Optional[str] = None

    # Transcription
    whisper_mode: str = "api"
    openai_api_key_whisper: Optional[str] = None

    # Observability
    sentry_dsn: Optional[str] = None
    langfuse_public_key: Optional[str] = None
    langfuse_secret_key: Optional[str] = None
    langfuse_host: str = "https://cloud.langfuse.com"

    # Email
    email_provider: Optional[str] = None
    email_api_key: Optional[str] = None
    email_from_address: Optional[str] = None


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
