"""Application settings using pydantic-settings."""
from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class BaseAppSettings(BaseSettings):
    """Base settings read from environment / .env file."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    log_format: str = "console"
    google_application_credentials: str = ""
    google_cloud_project: str = ""
    gemini_api_key: str = ""
    fixtures_path: str = "data/fixtures/exams.json"
    scheduling_api_url: str = "http://localhost:8003"
