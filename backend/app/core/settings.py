"""Application settings and environment-based configuration."""
from __future__ import annotations

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Centralized runtime configuration."""

    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "gpt-oss:20b"
    OLLAMA_TIMEOUT: int = 120

    INTENT_SERVICE_HOST: str = "intent-service"
    INTENT_SERVICE_PORT: int = 50051
    INTENT_SERVICE_TIMEOUT: int = 20
    INTENT_CONFIDENCE_THRESHOLD: float = 0.30

    APP_NAME: str = "Banking AI Agent"
    APP_VERSION: str = "1.0.0"
    DEBUG: str | bool = False

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()
