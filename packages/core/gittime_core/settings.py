import tempfile
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="GITTIME_",
        extra="ignore",
    )

    database_url: str = "postgresql+asyncpg://gittime_api_user:gittime_api@localhost:5432/gittime"
    ingest_database_url: str = (
        "postgresql+asyncpg://gittime_ingest_user:gittime_ingest@localhost:5432/gittime"
    )
    migration_database_url: str = (
        "postgresql+asyncpg://gittime_admin:gittime_admin@localhost:5432/gittime"
    )
    redis_url: str = "redis://localhost:6379/0"
    web_origin: str = "http://localhost:3000"
    scratch_root: Path = Path(tempfile.gettempdir()) / "gittime"
    max_commits: int = Field(default=100_000, ge=1, le=1_000_000)
    github_token: str | None = Field(default=None, validation_alias="GITHUB_TOKEN")


@lru_cache
def get_settings() -> Settings:
    return Settings()
