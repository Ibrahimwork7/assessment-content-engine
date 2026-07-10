"""Tests for the dataset registry."""

import json
from pathlib import Path
from unittest.mock import MagicMock

import pandas as pd
import pytest

from assessment_content_engine.core import StorageError
from assessment_content_engine.registry import (
    DECLARED_DATASETS,
    AssessmentType,
    DatasetDeclaration,
    DatasetRegistrationMetadata,
    DatasetStatus,
    active_datasets,
    build_dataset_registration_metadata,
    build_registry,
    datasets_for_type,
    get_dataset,
    register_dataset,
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


def write_registration_artifacts(
    metadata_dir: Path,
    version_dir: Path,
    name: str,
    version: str = "1.0.0",
) -> tuple[Path, Path]:
    version_dir.mkdir(parents=True, exist_ok=True)
    (version_dir / f"{name}.parquet").write_bytes(b"parquet")
    manifest = {
        "dataset_name": name,
        "dataset_version": version,
        "record_count": 7,
        "download_date": "2026-07-08",
        "files": {
            f"{name}.csv": {"sha256": "a" * 64, "bytes": 100},
            f"{name}.parquet": {"sha256": "b" * 64, "bytes": 80},
        },
    }
    statistics = {"dataset_name": name, "record_count": 7, "statistics": {}}
    metadata_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = metadata_dir / "manifest.json"
    statistics_path = metadata_dir / "statistics.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    statistics_path.write_text(json.dumps(statistics), encoding="utf-8")
    return manifest_path, statistics_path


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


def test_build_dataset_registration_metadata_reads_manifest_and_statistics(
    tmp_path: Path,
) -> None:
    manifest_path, statistics_path = write_registration_artifacts(
        tmp_path / "metadata" / "sudoku",
        tmp_path / "processed" / "sudoku" / "v1.0.0",
        "sudoku",
    )

    metadata = build_dataset_registration_metadata(
        manifest_path=manifest_path,
        statistics_path=statistics_path,
        version_dir=tmp_path / "processed" / "sudoku" / "v1.0.0",
    )

    assert metadata == DatasetRegistrationMetadata(
        dataset_name="sudoku",
        version="1.0.0",
        storage_path="datasets/sudoku/v1.0.0/sudoku.parquet",
        format="parquet",
        row_count=7,
        checksum="b" * 64,
        status="active",
        created_at="2026-07-08T00:00:00+00:00",
    )


def test_build_dataset_registration_metadata_rejects_statistics_mismatch(
    tmp_path: Path,
) -> None:
    manifest_path, statistics_path = write_registration_artifacts(
        tmp_path / "metadata" / "sudoku",
        tmp_path / "processed" / "sudoku" / "v1.0.0",
        "sudoku",
    )
    statistics_path.write_text(
        json.dumps({"dataset_name": "sudoku", "record_count": 8, "statistics": {}}),
        encoding="utf-8",
    )

    with pytest.raises(StorageError):
        build_dataset_registration_metadata(
            manifest_path=manifest_path,
            statistics_path=statistics_path,
            version_dir=tmp_path / "processed" / "sudoku" / "v1.0.0",
        )


def test_register_dataset_upserts_expected_payload(monkeypatch: pytest.MonkeyPatch) -> None:
    client = MagicMock()
    monkeypatch.setattr("assessment_content_engine.registry.get_supabase_client", lambda: client)
    metadata = DatasetRegistrationMetadata(
        dataset_name="sudoku",
        version="1.0.0",
        storage_path="datasets/sudoku/v1.0.0/sudoku.parquet",
        format="parquet",
        row_count=7,
        checksum="b" * 64,
        status="active",
        created_at="2026-07-08T00:00:00+00:00",
    )

    result = register_dataset(metadata)

    assert result is metadata
    client.table.assert_called_once_with("datasets")
    client.table.return_value.upsert.assert_called_once_with(
        metadata.to_payload(),
        on_conflict="dataset_name,version,format",
    )
    client.table.return_value.upsert.return_value.execute.assert_called_once_with()


def test_register_dataset_duplicate_runs_are_idempotent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = MagicMock()
    monkeypatch.setattr("assessment_content_engine.registry.get_supabase_client", lambda: client)
    metadata = DatasetRegistrationMetadata(
        dataset_name="word_search",
        version="1.0.0",
        storage_path="datasets/word_search/v1.0.0/word_search.parquet",
        format="parquet",
        row_count=3,
        checksum="c" * 64,
        status="active",
        created_at="2026-07-08T00:00:00+00:00",
    )

    register_dataset(metadata)
    register_dataset(metadata)

    assert client.table.return_value.upsert.call_count == 2
    assert client.table.return_value.upsert.call_args_list[0] == (
        (metadata.to_payload(),),
        {"on_conflict": "dataset_name,version,format"},
    )
    assert client.table.return_value.upsert.call_args_list[1] == (
        (metadata.to_payload(),),
        {"on_conflict": "dataset_name,version,format"},
    )


def test_export_dataset_triggers_registration_after_integrity(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import dataset_output

    calls: list[dict[str, Path]] = []

    def fake_register_dataset_artifacts(
        *,
        manifest_path: Path,
        statistics_path: Path,
        version_dir: Path,
    ) -> None:
        calls.append(
            {
                "manifest_path": manifest_path,
                "statistics_path": statistics_path,
                "version_dir": version_dir,
            }
        )

    monkeypatch.setattr(dataset_output, "PROCESSED_DIR", tmp_path / "processed")
    monkeypatch.setattr(dataset_output, "METADATA_DIR", tmp_path / "metadata")
    monkeypatch.setattr(
        dataset_output,
        "register_dataset_artifacts",
        fake_register_dataset_artifacts,
    )

    out_dir = dataset_output.export_dataset(
        pd.DataFrame([{"puzzle": "1", "solution": "1", "clue_count": 1}]),
        name="sudoku",
        version="1.0.0",
        manifest_fields={
            "source_url": "https://example.com",
            "download_date": "2026-07-08",
            "license": "MIT",
            "license_url": "https://example.com/license",
        },
        report_markdown="# Report\n",
    )

    assert out_dir == tmp_path / "processed" / "sudoku" / "v1.0.0"
    assert calls == [
        {
            "manifest_path": tmp_path / "metadata" / "sudoku" / "manifest.json",
            "statistics_path": tmp_path / "metadata" / "sudoku" / "statistics.json",
            "version_dir": out_dir,
        }
    ]
