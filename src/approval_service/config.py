"""Application settings loaded from the environment and an optional .env file."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for the service.

    Values are read from environment variables (prefixed ``APPROVAL_``) and an
    optional ``.env`` file. Example: ``APPROVAL_DATABASE_URL``, ``APPROVAL_APP_ENV``.
    """

    model_config = SettingsConfigDict(
        env_prefix="APPROVAL_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "sqlite+aiosqlite:///./approval.db"
    app_env: str = "local"


@lru_cache
def get_settings() -> Settings:
    """Return a cached ``Settings`` instance."""
    return Settings()
