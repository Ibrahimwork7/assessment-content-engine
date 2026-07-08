"""Secure project path management.

Defines the project root and canonical data/log directories, and provides
``safe_join`` — the required entry point for turning externally influenced
relative paths into absolute ones. All future file access that involves a
user- or data-supplied path component must go through ``safe_join``.
"""

from __future__ import annotations

from pathlib import Path

from assessment_content_engine.core.errors import StorageError

PROJECT_ROOT = Path(__file__).resolve().parents[3]

DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
METADATA_DIR = DATA_DIR / "metadata"
LOGS_DIR = PROJECT_ROOT / "logs"


def safe_join(base_path: Path, requested_path: str | Path) -> Path:
    """Join ``requested_path`` onto ``base_path``, guaranteeing containment.

    Returns the fully resolved absolute path. Raises ``StorageError`` if the
    result would escape ``base_path`` via ``..`` traversal, an absolute path,
    or a symlink pointing outside the base directory.
    """
    base = base_path.resolve()
    candidate = (base / requested_path).resolve()
    if candidate != base and not candidate.is_relative_to(base):
        raise StorageError(
            f"Path {requested_path!r} escapes base directory {base_path!r}"
        )
    return candidate
