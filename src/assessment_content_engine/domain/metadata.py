"""Shared dataset metadata models.

Canonical records describing datasets, their versions, provenance, and the
summaries produced by validation and export. These are plain data holders with
their own structural validation; they contain no business logic.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime

from assessment_content_engine.domain.checks import ensure

_SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True, slots=True)
class DatasetVersion:
    """A semantic version string (MAJOR.MINOR.PATCH)."""

    version: str

    def __post_init__(self) -> None:
        ensure(_SEMVER_RE.match(self.version), f"version {self.version!r} must be semantic (X.Y.Z)")


@dataclass(frozen=True, slots=True)
class SourceInfo:
    """Where a dataset originally came from."""

    name: str
    url: str
    downloaded: date

    def __post_init__(self) -> None:
        ensure(self.name.strip(), "source name must not be empty")
        ensure(self.url.strip(), "source url must not be empty")


@dataclass(frozen=True, slots=True)
class LicenseInfo:
    """The license a dataset is distributed under."""

    name: str
    url: str
    notice_file: str | None = None

    def __post_init__(self) -> None:
        ensure(self.name.strip(), "license name must not be empty")
        ensure(self.url.strip(), "license url must not be empty")


@dataclass(frozen=True, slots=True)
class FileChecksum:
    """A single produced file with its SHA-256 digest and size."""

    name: str
    sha256: str
    size_bytes: int

    def __post_init__(self) -> None:
        ensure(self.name.strip(), "file name must not be empty")
        ensure(_SHA256_RE.match(self.sha256), "sha256 must be 64 lowercase hex characters")
        ensure(self.size_bytes >= 0, "size_bytes must not be negative")


@dataclass(frozen=True, slots=True)
class DatasetMetadata:
    """Identifying and provenance metadata for one dataset version."""

    dataset_name: str
    version: DatasetVersion
    schema_version: DatasetVersion
    source: SourceInfo
    license: LicenseInfo
    record_count: int
    created_at: datetime

    def __post_init__(self) -> None:
        ensure(self.dataset_name.strip(), "dataset_name must not be empty")
        ensure(self.record_count >= 0, "record_count must not be negative")


@dataclass(frozen=True, slots=True)
class Manifest:
    """A dataset's metadata together with the checksummed files it produced."""

    metadata: DatasetMetadata
    files: tuple[FileChecksum, ...]

    def __post_init__(self) -> None:
        ensure(self.files, "manifest must list at least one file")
        names = [file.name for file in self.files]
        ensure(len(names) == len(set(names)), "manifest file names must be unique")


@dataclass(frozen=True, slots=True)
class ValidationSummary:
    """Counts produced by validating a dataset's records."""

    total_records: int
    valid_records: int
    invalid_records: int
    errors: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        ensure(self.total_records >= 0, "total_records must not be negative")
        ensure(self.valid_records >= 0, "valid_records must not be negative")
        ensure(self.invalid_records >= 0, "invalid_records must not be negative")
        ensure(
            self.valid_records + self.invalid_records == self.total_records,
            "valid_records + invalid_records must equal total_records",
        )


@dataclass(frozen=True, slots=True)
class ExportSummary:
    """The result of exporting a dataset to one or more formats."""

    formats: tuple[str, ...]
    record_count: int
    files: tuple[FileChecksum, ...]

    def __post_init__(self) -> None:
        ensure(self.formats, "export must list at least one format")
        ensure(self.record_count >= 0, "record_count must not be negative")
