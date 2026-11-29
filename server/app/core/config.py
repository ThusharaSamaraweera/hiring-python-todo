from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "TODO API"
    app_description: str = "REST API for TODO management"
    app_version: str = "0.1.0"
    app_env: Literal["development", "testing", "production"] = "development"


@lru_cache
def get_settings() -> Settings:
    return Settings()
