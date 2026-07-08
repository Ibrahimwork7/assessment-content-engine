"""Tests for secure path management."""

from pathlib import Path

import pytest

from assessment_content_engine.core.errors import StorageError
from assessment_content_engine.core.paths import (
    DATA_DIR,
    PROJECT_ROOT,
    safe_join,
)


def test_project_root_is_the_repository_root() -> None:
    assert (PROJECT_ROOT / "pyproject.toml").is_file()
    assert DATA_DIR == PROJECT_ROOT / "data"


def test_safe_join_allows_paths_inside_base(tmp_path: Path) -> None:
    result = safe_join(tmp_path, "raw/example.csv")
    assert result == tmp_path.resolve() / "raw" / "example.csv"


def test_safe_join_allows_nested_relative_paths(tmp_path: Path) -> None:
    result = safe_join(tmp_path, Path("a") / "b" / "c.txt")
    assert result.is_relative_to(tmp_path.resolve())


def test_safe_join_rejects_parent_traversal(tmp_path: Path) -> None:
    with pytest.raises(StorageError):
        safe_join(tmp_path, "../../.env")


def test_safe_join_rejects_traversal_hidden_mid_path(tmp_path: Path) -> None:
    with pytest.raises(StorageError):
        safe_join(tmp_path, "raw/../../../etc/passwd")


def test_safe_join_rejects_absolute_path_outside_base(tmp_path: Path) -> None:
    outside = tmp_path.parent / "elsewhere.txt"
    with pytest.raises(StorageError):
        safe_join(tmp_path, outside)


def test_safe_join_traversal_that_stays_inside_is_allowed(tmp_path: Path) -> None:
    # a/../b resolves to b, which is still inside the base directory.
    result = safe_join(tmp_path, "a/../b.txt")
    assert result == tmp_path.resolve() / "b.txt"
