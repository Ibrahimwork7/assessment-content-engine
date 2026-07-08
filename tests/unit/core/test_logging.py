"""Tests for logging configuration."""

import logging
from collections.abc import Iterator

import pytest
from pydantic_settings import SettingsConfigDict

from assessment_content_engine.core.config import Settings
from assessment_content_engine.core.logging import _EngineConsoleHandler, configure_logging


class IsolatedSettings(Settings):
    """Settings that never read a local .env file, for test isolation."""

    model_config = SettingsConfigDict(env_file=None)


@pytest.fixture(autouse=True)
def clean_engine_handlers() -> Iterator[None]:
    """Remove engine handlers before and after each test."""

    def _remove() -> None:
        root = logging.getLogger()
        for handler in list(root.handlers):
            if isinstance(handler, _EngineConsoleHandler):
                root.removeHandler(handler)

    _remove()
    yield
    _remove()


def _engine_handler_count() -> int:
    return sum(
        isinstance(handler, _EngineConsoleHandler) for handler in logging.getLogger().handlers
    )


def test_configure_logging_adds_one_console_handler() -> None:
    configure_logging(IsolatedSettings())
    assert _engine_handler_count() == 1


def test_configure_logging_is_idempotent() -> None:
    settings = IsolatedSettings()
    configure_logging(settings)
    configure_logging(settings)
    configure_logging(settings)
    assert _engine_handler_count() == 1


def test_log_level_comes_from_settings() -> None:
    configure_logging(IsolatedSettings(log_level="ERROR"))
    assert logging.getLogger().level == logging.ERROR


def test_reconfigure_updates_level_without_duplicating_handlers() -> None:
    configure_logging(IsolatedSettings(log_level="INFO"))
    configure_logging(IsolatedSettings(log_level="DEBUG"))
    assert logging.getLogger().level == logging.DEBUG
    assert _engine_handler_count() == 1
