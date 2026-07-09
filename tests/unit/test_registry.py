"""Tests for the dataset registry."""

import json
from pathlib import Path

import pytest

from assessment_content_engine.core import StorageError
from assessment_content_engine.registry import (
    DECLARED_DATASETS,
    AssessmentType,
    DatasetDeclaration,
    DatasetStatus,
    active_datasets,
    build_registry,
    datasets_for_type,
    get_dataset,
)

VALID_SHA = "a" * 64


def write_manifest(metadata_dir: Path, name: str, version: str = "1.0.0") -> None:
    manifest = {
        "dataset_name": name,
        "dataset_version": version,
        "schema_version": "1.0.0",
        "record_count": 42,
        "source_url": f"https://example.com/{name}",
        "download_date": "2026-07-08",
        "license": "MIT",
        "license_url": "https://example.com/license",
        "files": {
            f"{name}.csv": {"sha256": VALID_SHA, "bytes": 100},
            f"{name}.parquet": {"sha256": "b" * 64, "bytes": 80},
        },
    }
    target = metadata_dir / name / "manifest.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(manifest), encoding="utf-8")


DECLS = (
    DatasetDeclaration("puzzles_a", AssessmentType.CROSSWORD, "Source A"),
    DatasetDeclaration("puzzles_b", AssessmentType.WORD_SEARCH, "Source B"),
    DatasetDeclaration(
        "puzzles_old", AssessmentType.CROSSWORD, "Source C", status=DatasetStatus.DEPRECATED
    ),
)


@pytest.fixture
def registry_dir(tmp_path: Path) -> Path:
    for decl in DECLS:
        write_manifest(tmp_path, decl.name)
    return tmp_path


def test_build_registry_reads_all_declared_manifests(registry_dir: Path) -> None:
    registry = build_registry(registry_dir, DECLS)
    assert len(registry) == 3
    entry = get_dataset(registry, "puzzles_a")
    assert entry.assessment_type is AssessmentType.CROSSWORD
    assert entry.source.name == "Source A"
    assert entry.version.version == "1.0.0"
    assert entry.record_count == 42
    assert entry.license.name == "MIT"


def test_entry_exposes_file_locations_and_checksums(registry_dir: Path) -> None:
    entry = get_dataset(build_registry(registry_dir, DECLS), "puzzles_a")
    # Files are sorted by name: csv then parquet.
    assert [file.name for file in entry.files] == ["puzzles_a.csv", "puzzles_a.parquet"]
    assert entry.files[0].sha256 == VALID_SHA
    paths = entry.file_paths()
    assert paths[0].name == "puzzles_a.csv"
    assert paths[0].parent.name == "v1.0.0"


def test_missing_manifest_raises_storage_error(tmp_path: Path) -> None:
    with pytest.raises(StorageError):
        build_registry(tmp_path, DECLS)  # nothing written


def test_get_dataset_unknown_name_raises_keyerror(registry_dir: Path) -> None:
    with pytest.raises(KeyError):
        get_dataset(build_registry(registry_dir, DECLS), "does_not_exist")


def test_datasets_for_type_filters(registry_dir: Path) -> None:
    registry = build_registry(registry_dir, DECLS)
    crosswords = datasets_for_type(registry, AssessmentType.CROSSWORD)
    assert {entry.name for entry in crosswords} == {"puzzles_a", "puzzles_old"}


def test_active_datasets_excludes_deprecated(registry_dir: Path) -> None:
    registry = build_registry(registry_dir, DECLS)
    active = active_datasets(registry)
    assert {entry.name for entry in active} == {"puzzles_a", "puzzles_b"}


def test_default_registry_matches_committed_manifests() -> None:
    """The three real, committed manifests parse into a valid registry."""
    registry = build_registry()
    names = {entry.name for entry in registry}
    assert names == {"sudoku", "word_search", "crossword_answers", "crossword_clues"}
    assert {decl.name for decl in DECLARED_DATASETS} == names
    for entry in registry:
        assert entry.record_count > 0
        assert entry.manifest_path.is_file()
