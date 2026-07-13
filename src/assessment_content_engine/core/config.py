"""Application configuration.

Settings are read from ``ASSESSMENT_ENGINE_*`` environment variables, with
optional loading from a local ``.env`` file (see ``.env.example``). Values are
validated at construction time; invalid configuration fails fast.

This module centralizes all application configuration, including the
optional Supabase metadata integration.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

Environment = Literal["development", "staging", "production"]
LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


class Settings(BaseSettings):
    """Validated application settings, immutable after construction."""

    model_config = SettingsConfigDict(
        env_prefix="ASSESSMENT_ENGINE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
    )

    # ------------------------------------------------------------------
    # Application
    # ------------------------------------------------------------------

    environment: Environment = "development"
    log_level: LogLevel = "INFO"
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)

    # ------------------------------------------------------------------
    # Supabase (optional)
    # ------------------------------------------------------------------

    supabase_url: str | None = Field(
        default=None,
        validation_alias=AliasChoices("SUPABASE_URL", "ASSESSMENT_ENGINE_SUPABASE_URL"),
    )
    supabase_anon_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "SUPABASE_ANON_KEY",
            "ASSESSMENT_ENGINE_SUPABASE_ANON_KEY",
        ),
    )
    supabase_service_role_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "SUPABASE_SERVICE_ROLE_KEY",
            "ASSESSMENT_ENGINE_SUPABASE_SERVICE_ROLE_KEY",
        ),
    )

    @field_validator("environment", mode="before")
    @classmethod
    def _normalize_environment(cls, value: object) -> object:
        return value.lower() if isinstance(value, str) else value

    @field_validator("log_level", mode="before")
    @classmethod
    def _normalize_log_level(cls, value: object) -> object:
        return value.upper() if isinstance(value, str) else value


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide settings instance (constructed once, cached)."""
    return Settings()
