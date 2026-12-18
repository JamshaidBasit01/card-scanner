from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./data/cards.db"
    upload_dir: str = "./data/uploads"

    # Online AI providers (nothing is downloaded; images are read through their APIs)
    extractor: str = "auto"  # auto | claude | openai | gemini
    anthropic_api_key: str | None = None
    claude_model: str = "claude-sonnet-5-5"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.0-flash"
    # Second look at the card to fix wrong digits/letters. Slower, noticeably more accurate.
    verify_pass: bool = True

    default_region: str = "PK"
    max_upload_mb: int = 10
    cors_origins: str = "*"
    enable_db_viewer: bool = True  # turn OFF in production


@lru_cache
def get_settings() -> Settings:
    return Settings()
