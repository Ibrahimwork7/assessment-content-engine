"""Tests for the shared metadata domain models."""

from datetime import date, datetime

import pytest

from assessment_content_engine.core import DataValidationError
from assessment_content_engine.domain import (
    DatasetMetadata,
    DatasetVersion,
    ExportSummary,
    FileChecksum,
    LicenseInfo,
    Manifest,
    SourceInfo,
    ValidationSummary,
)

VALID_SHA = "a" * 64


def make_metadata() -> DatasetMetadata:
    return DatasetMetadata(
        dataset_name="word_search",
        version=DatasetVersion("1.0.0"),
        schema_version=DatasetVersion("1.0.0"),
        source=SourceInfo("dwyl", "https://example.com", date(2026, 7, 8)),
        license=LicenseInfo("Unlicense", "https://example.com/license"),
        record_count=100,
        created_at=datetime(2026, 7, 8, 12, 0, 0),
    )


def test_dataset_version_accepts_semver() -> None:
    assert DatasetVersion("2.10.3").version == "2.10.3"


@pytest.mark.parametrize("bad", ["1.0", "v1.0.0", "1.0.0-alpha", "", "abc"])
def test_dataset_version_rejects_non_semver(bad: str) -> None:
    with pytest.raises(DataValidationError):
        DatasetVersion(bad)


def test_source_and_license_require_non_empty_fields() -> None:
    with pytest.raises(DataValidationError):
        SourceInfo("", "https://example.com", date(2026, 7, 8))
    with pytest.raises(DataValidationError):
        LicenseInfo("MIT", "  ")


def test_file_checksum_validates_digest_and_size() -> None:
    ok = FileChecksum("words.csv", VALID_SHA, 10)
    assert ok.sha256 == VALID_SHA
    with pytest.raises(DataValidationError):
        FileChecksum("words.csv", "ABC", 10)  # not 64 lowercase hex
    with pytest.raises(DataValidationError):
        FileChecksum("words.csv", VALID_SHA, -1)


def test_metadata_rejects_negative_record_count() -> None:
    with pytest.raises(DataValidationError):
        DatasetMetadata(
            dataset_name="x",
            version=DatasetVersion("1.0.0"),
            schema_version=DatasetVersion("1.0.0"),
            source=SourceInfo("s", "https://e.com", date(2026, 7, 8)),
            license=LicenseInfo("MIT", "https://e.com/l"),
            record_count=-1,
            created_at=datetime(2026, 7, 8),
        )


def test_manifest_requires_files_and_unique_names() -> None:
    file = FileChecksum("words.csv", VALID_SHA, 10)
    assert Manifest(make_metadata(), (file,)).files == (file,)
    with pytest.raises(DataValidationError):
        Manifest(make_metadata(), ())
    with pytest.raises(DataValidationError):
        Manifest(make_metadata(), (file, file))  # duplicate name


def test_validation_summary_counts_must_reconcile() -> None:
    assert ValidationSummary(10, 8, 2).valid_records == 8
    with pytest.raises(DataValidationError):
        ValidationSummary(10, 8, 1)  # 8 + 1 != 10
    with pytest.raises(DataValidationError):
        ValidationSummary(-1, 0, 0)


def test_export_summary_requires_formats() -> None:
    file = FileChecksum("words.parquet", VALID_SHA, 10)
    assert ExportSummary(("parquet", "csv"), 5, (file,)).record_count == 5
    with pytest.raises(DataValidationError):
        ExportSummary((), 5, (file,))


def test_models_are_immutable() -> None:
    version = DatasetVersion("1.0.0")
    with pytest.raises(AttributeError):
        version.version = "2.0.0"  # type: ignore[misc]
