"""Tests for the FastAPI application foundation: factory, health, error handling."""

from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from assessment_content_engine import __version__
from assessment_content_engine.api import create_app
from assessment_content_engine.core import (
    ConfigurationError,
    DataValidationError,
    EngineError,
    IntegrityError,
    StorageError,
    get_settings,
)


@pytest.fixture(autouse=True)
def fresh_settings_cache() -> Iterator[None]:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


# --- Application factory ---


def test_create_app_returns_configured_fastapi_instance() -> None:
    app = create_app()
    assert isinstance(app, FastAPI)
    assert app.title == "Assessment Content Engine"
    assert app.version == __version__


def test_create_app_builds_independent_instances() -> None:
    assert create_app() is not create_app()


def test_app_starts_and_stops_via_lifespan() -> None:
    with TestClient(create_app()) as client:
        assert client.get("/health").status_code == 200


# --- Health endpoint ---


def test_health_returns_status_version_environment() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "version": __version__,
        "environment": "development",
    }


def test_health_reflects_configured_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ASSESSMENT_ENGINE_ENVIRONMENT", "production")
    get_settings.cache_clear()
    with TestClient(create_app()) as client:
        assert client.get("/health").json()["environment"] == "production"


# --- Exception handlers ---


@pytest.mark.parametrize(
    ("error_class", "expected_status"),
    [
        (DataValidationError, 422),
        (ConfigurationError, 500),
        (StorageError, 500),
        (IntegrityError, 500),
    ],
)
def test_engine_errors_map_to_http_status(
    error_class: type[EngineError], expected_status: int
) -> None:
    app = create_app()

    @app.get("/boom")
    async def boom() -> None:
        raise error_class("internal-secret-path C:/data/raw/private.csv")

    with TestClient(app) as client:
        response = client.get("/boom")
    assert response.status_code == expected_status
    assert "internal-secret-path" not in response.text
    assert "Traceback" not in response.text
    assert "detail" in response.json()
