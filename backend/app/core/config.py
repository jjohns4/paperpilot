"""Application settings for the PaperPilot backend foundation."""

from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    """Environment-backed settings with safe local development defaults."""

    model_config = SettingsConfigDict(
        env_prefix="",
        case_sensitive=False,
        extra="ignore",
        env_file=ROOT_ENV_FILE,
        env_file_encoding="utf-8",
    )

    app_env: str = "development"
    database_url: str = "postgresql+psycopg://paperpilot:paperpilot@localhost:5432/paperpilot"
    redis_url: str = "redis://localhost:6379/0"
    upload_dir: str = "../storage/uploads"
    paperpilot_access_token: SecretStr | None = None
    upload_max_mb: int = 50
    openai_api_key: SecretStr | None = None
    openai_default_model: str = "gpt-5.5"
    openai_embedding_model: str = "text-embedding-3-small"


@lru_cache
def get_settings() -> Settings:
    """Return a cached settings instance for future dependency injection."""
    return Settings()
