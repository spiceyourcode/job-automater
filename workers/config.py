"""Env configuration for workers — loaded once at import time."""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_REPO_ROOT = Path(__file__).parent.parent
_ENV_FILE = _REPO_ROOT / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"
                                                                                   
    openai_api_key: str = ""
    qrok_api_key: str = ""
    groq_api_key: str = ""
    google_api_key: str = ""
    openrouter_api_key: str = ""
    open_router_api_key: str = ""
    openrouter_model: str = "openrouter/free"
    database_url: str = (
        "postgresql://jobautomater:jobautomater@127.0.0.1:5432/jobautomater"
    )
                                                                               
    submit_dry_run: bool = True
    greenhouse_job_board_api_key: str = ""
    lever_api_key: str = ""
    ashby_api_key: str = ""
    workday_client_id: str = ""
    s3_endpoint: str = "http://127.0.0.1:9000"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin"
    s3_bucket: str = "jobautomater"
    s3_region: str = "us-east-1"
    resend_api_key: str = ""
    email_from: str = "noreply@jobautomater.local"
    app_url: str = "http://localhost:3000"
    sentry_worker_dsn: str = ""
    node_env: str = "development"


settings = Settings()
