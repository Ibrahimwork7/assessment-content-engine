"""Core infrastructure for the Assessment Content Engine.

Public foundation layer used by all pipeline components: configuration,
secure paths, logging, the error hierarchy, and hashing utilities.
"""

from assessment_content_engine.core.config import Settings, get_settings
from assessment_content_engine.core.errors import (
    ConfigurationError,
    DataValidationError,
    EngineError,
    IntegrityError,
    StorageError,
)
from assessment_content_engine.core.hashing import hash_bytes, hash_file, hash_text
from assessment_content_engine.core.logging import configure_logging
from assessment_content_engine.core.paths import (
    DATA_DIR,
    LOGS_DIR,
    METADATA_DIR,
    PROCESSED_DATA_DIR,
    PROJECT_ROOT,
    RAW_DATA_DIR,
    safe_join,
)

__all__ = [
    "DATA_DIR",
    "LOGS_DIR",
    "METADATA_DIR",
    "PROCESSED_DATA_DIR",
    "PROJECT_ROOT",
    "RAW_DATA_DIR",
    "ConfigurationError",
    "DataValidationError",
    "EngineError",
    "IntegrityError",
    "Settings",
    "StorageError",
    "configure_logging",
    "get_settings",
    "hash_bytes",
    "hash_file",
    "hash_text",
    "safe_join",
]
