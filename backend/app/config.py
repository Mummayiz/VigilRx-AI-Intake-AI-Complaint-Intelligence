"""Application configuration.

All configuration is loaded from environment variables (see .env.example).
Uses pydantic-settings so values are validated and typed at startup.
"""
from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralised, validated application settings."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # --- Application ---
    app_name: str = "VigilRx"
    environment: str = Field(default="development")
    debug: bool = Field(default=True)
    api_prefix: str = "/api/v1"

    # --- CORS ---
    cors_origins: List[str] = Field(
        default=["http://localhost:5173", "http://localhost:3000"]
    )

    # --- Database ---
    # Zero-config default: a local SQLite file so the app runs with no external
    # services. For production/Postgres set DATABASE_URL, e.g.
    #   postgresql+psycopg://postgres:postgres@localhost:5432/complaints_db
    database_url: str = Field(default="sqlite:///./vigilrx.db")

    # --- Groq / LLM ---
    groq_api_key: str = Field(default="")
    # Primary reasoning model. Llama 3.3 70B gives the strongest reasoning;
    # Gemma2-9B-IT is a faster / cheaper alternative.
    llm_model: str = Field(default="llama-3.3-70b-versatile")
    llm_fallback_model: str = Field(default="gemma2-9b-it")
    llm_temperature: float = Field(default=0.1)
    llm_max_tokens: int = Field(default=4096)
    llm_timeout: int = Field(default=60)

    # --- Uploads ---
    max_upload_size_mb: int = Field(default=15)
    allowed_extensions: List[str] = Field(
        default=[".pdf", ".docx", ".txt", ".eml", ".msg"]
    )


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (single load per process)."""
    return Settings()


settings = get_settings()
