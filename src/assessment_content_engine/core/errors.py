"""Project exception hierarchy.

All errors raised by the Assessment Content Engine inherit from ``EngineError``
so callers can catch engine failures with a single except clause while still
distinguishing the failure class. Future modules must raise these (or
subclasses of them) instead of bare built-in exceptions.
"""

from __future__ import annotations


class EngineError(Exception):
    """Base class for all Assessment Content Engine errors."""


class ConfigurationError(EngineError):
    """Invalid, missing, or inconsistent application configuration."""


class DataValidationError(EngineError):
    """A record, dataset, or artifact failed validation rules."""


class StorageError(EngineError):
    """A filesystem or storage operation failed or was rejected (including unsafe paths)."""


class IntegrityError(EngineError):
    """Content integrity violation: hash mismatch, corrupt artifact, or inconsistent state."""
