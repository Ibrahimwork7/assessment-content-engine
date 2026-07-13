"""Tests for application configuration."""

import pytest
from pydantic import ValidationError
from pydantic_settings import SettingsConfigDict

from assessment_content_engine.core.config import Settings, get_settings


class IsolatedSettings(Settings):
    """Settings that never read a local .env file, for test isolation."""

    model_config = SettingsConfigDict(env_file=None)


def test_defaults() -> None:
    settings = IsolatedSettings()
    assert settings.environment == "development"
    assert settings.log_level == "INFO"
    assert settings.host == "127.0.0.1"
    assert settings.port == 8000


def test_environment_variables_override_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ASSESSMENT_ENGINE_ENVIRONMENT", "PRODUCTION")
    monkeypatch.setenv("ASSESSMENT_ENGINE_LOG_LEVEL", "debug")
    monkeypatch.setenv("ASSESSMENT_ENGINE_HOST", "10.0.0.5")
    monkeypatch.setenv("ASSESSMENT_ENGINE_PORT", "9001")
    settings = IsolatedSettings()
    assert settings.environment == "production"  # normalized to lowercase
    assert settings.log_level == "DEBUG"  # normalized to uppercase
    assert settings.host == "10.0.0.5"
    assert settings.port == 9001


def test_supabase_uses_existing_unprefixed_environment_variables(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "anon-test")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "service-test")

    settings = IsolatedSettings()

    assert settings.supabase_url == "https://example.supabase.co"
    assert settings.supabase_anon_key == "anon-test"
    assert settings.supabase_service_role_key == "service-test"


def test_invalid_environment_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ASSESSMENT_ENGINE_ENVIRONMENT", "galaxy")
    with pytest.raises(ValidationError):
        IsolatedSettings()


def test_invalid_log_level_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ASSESSMENT_ENGINE_LOG_LEVEL", "LOUD")
    with pytest.raises(ValidationError):
        IsolatedSettings()


@pytest.mark.parametrize("port", ["0", "-1", "65536", "not-a-number"])
def test_invalid_port_rejected(monkeypatch: pytest.MonkeyPatch, port: str) -> None:
    monkeypatch.setenv("ASSESSMENT_ENGINE_PORT", port)
    with pytest.raises(ValidationError):
        IsolatedSettings()


def test_settings_are_immutable() -> None:
    settings = IsolatedSettings()
    with pytest.raises(ValidationError):
        settings.port = 9999


def test_get_settings_is_cached() -> None:
    get_settings.cache_clear()
    try:
        assert get_settings() is get_settings()
    finally:
        get_settings.cache_clear()
