"""Supabase client factory."""

from __future__ import annotations

from functools import lru_cache

from supabase import Client, create_client

from assessment_content_engine.core.config import get_settings
from assessment_content_engine.core.errors import ConfigurationError


@lru_cache(maxsize=1)
def get_supabase_client() -> Client:
    """Return the application's cached Supabase client."""

    settings = get_settings()

    if not settings.supabase_url:
        raise ConfigurationError(
            "ASSESSMENT_ENGINE_SUPABASE_URL is not configured."
        )

    if not settings.supabase_service_role_key:
        raise ConfigurationError(
            "ASSESSMENT_ENGINE_SUPABASE_SERVICE_ROLE_KEY is not configured."
        )

    return create_client(
        settings.supabase_url,
        settings.supabase_service_role_key,
    )