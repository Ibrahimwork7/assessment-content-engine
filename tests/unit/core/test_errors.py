"""Tests for the project exception hierarchy."""

import pytest

from assessment_content_engine.core.errors import (
    ConfigurationError,
    DataValidationError,
    EngineError,
    IntegrityError,
    StorageError,
)

ALL_ERRORS = [ConfigurationError, DataValidationError, StorageError, IntegrityError]


@pytest.mark.parametrize("error_class", ALL_ERRORS)
def test_all_errors_inherit_from_engine_error(error_class: type[EngineError]) -> None:
    assert issubclass(error_class, EngineError)
    assert issubclass(error_class, Exception)


@pytest.mark.parametrize("error_class", ALL_ERRORS)
def test_errors_can_be_caught_as_engine_error(error_class: type[EngineError]) -> None:
    with pytest.raises(EngineError):
        raise error_class("boom")


def test_subclasses_are_distinct() -> None:
    assert not issubclass(ConfigurationError, DataValidationError)
    assert not issubclass(StorageError, IntegrityError)


def test_error_message_is_preserved() -> None:
    error = StorageError("path escaped base directory")
    assert str(error) == "path escaped base directory"
