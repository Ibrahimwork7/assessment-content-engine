"""Dataset registry — the single source of truth for datasets in the engine.

The registry describes each prepared dataset (assessment type, name, version,
source, license, file locations, checksums, record count, schema version, and
status) without loading any dataset contents. It combines two sources:

- a declarative table in this module, which owns the classification that the
  manifests do not carry: assessment type, source name, and active/deprecated
  status;
- each dataset's committed ``manifest.json``, which owns the version, schema
  version, record count, and per-file checksums.

Discovery reads the manifests; it never reads the Parquet/CSV/JSON data.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from enum import StrEnum
from pathlib import Path
from typing import Any, cast

from assessment_content_engine.core import (
    METADATA_DIR,
    PROCESSED_DATA_DIR,
    StorageError,
)
from assessment_content_engine.domain import (
    DatasetVersion,
    FileChecksum,
    LicenseInfo,
    SourceInfo,
)
from assessment_content_engine.supabase import get_supabase_client

LOGGER = logging.getLogger(__name__)
PRIMARY_DATASET_FORMAT = "parquet"


class AssessmentType(StrEnum):
    SUDOKU = "sudoku"
    WORD_SEARCH = "word_search"
    CROSSWORD = "crossword"


class DatasetStatus(StrEnum):
    ACTIVE = "active"
    DEPRECATED = "deprecated"


@dataclass(frozen=True, slots=True)
class DatasetDeclaration:
    """The classification of a dataset that its manifest does not record."""

    name: str
    assessment_type: AssessmentType
    source_name: str
    status: DatasetStatus = DatasetStatus.ACTIVE


@dataclass(frozen=True, slots=True)
class RegistryEntry:
    """A dataset's full registry record: declaration plus manifest metadata."""

    assessment_type: AssessmentType
    name: str
    version: DatasetVersion
    schema_version: DatasetVersion
    status: DatasetStatus
    source: SourceInfo
    license: LicenseInfo
    record_count: int
    files: tuple[FileChecksum, ...]
    manifest_path: Path

    @property
    def version_dir(self) -> Path:
        """The directory holding this dataset version's exported files."""
        return PROCESSED_DATA_DIR / self.name / f"v{self.version.version}"

    @property
    def statistics_path(self) -> Path:
        """The committed statistics.json for this dataset (beside its manifest)."""
        return self.manifest_path.parent / "statistics.json"

    def file_paths(self) -> tuple[Path, ...]:
        """The expected on-disk locations of the exported files (not read here)."""
        return tuple(self.version_dir / file.name for file in self.files)


@dataclass(frozen=True, slots=True)
class DatasetRegistrationMetadata:
    """Metadata-only Supabase record for a prepared dataset artifact."""

    dataset_name: str
    version: str
    storage_path: str
    format: str
    row_count: int
    checksum: str
    status: str
    created_at: str

    def to_payload(self) -> dict[str, object]:
        """Return the payload written to the Supabase ``datasets`` table."""
        return {
            "dataset_name": self.dataset_name,
            "version": self.version,
            "storage_path": self.storage_path,
            "format": self.format,
            "row_count": self.row_count,
            "checksum": self.checksum,
            "status": self.status,
            "created_at": self.created_at,
        }


# The datasets the engine knows about. Adding a prepared dataset means adding a
# line here; the rest of its metadata comes from its manifest.
DECLARED_DATASETS: tuple[DatasetDeclaration, ...] = (
    DatasetDeclaration("sudoku", AssessmentType.SUDOKU, "Ritvik19/Sudoku-Dataset (HuggingFace)"),
    DatasetDeclaration("word_search", AssessmentType.WORD_SEARCH, "dwyl/english-words"),
    DatasetDeclaration(
        "crossword_answers",
        AssessmentType.CROSSWORD,
        "Crossword Nexus Collaborative Word List",
    ),
    DatasetDeclaration("crossword_clues", AssessmentType.CROSSWORD, "WordNet 3.0"),
)


def _entry_from_manifest(declaration: DatasetDeclaration, manifest_path: Path) -> RegistryEntry:
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    source = SourceInfo(
        name=declaration.source_name,
        url=data["source_url"],
        downloaded=date.fromisoformat(data["download_date"]),
    )
    license_info = LicenseInfo(
        name=data["license"],
        url=data["license_url"],
        notice_file=data.get("license_notice_file"),
    )
    files = tuple(
        FileChecksum(name=name, sha256=info["sha256"], size_bytes=info["bytes"])
        for name, info in sorted(data["files"].items())
    )
    return RegistryEntry(
        assessment_type=declaration.assessment_type,
        name=data["dataset_name"],
        version=DatasetVersion(data["dataset_version"]),
        schema_version=DatasetVersion(data["schema_version"]),
        status=declaration.status,
        source=source,
        license=license_info,
        record_count=data["record_count"],
        files=files,
        manifest_path=manifest_path,
    )


def _read_json_object(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise StorageError(f"expected JSON object in {path}")
    return data


def _created_at_from_manifest(manifest: dict[str, Any]) -> str:
    created_at = manifest.get("created_at")
    if isinstance(created_at, str) and created_at:
        return created_at

    download_date = manifest.get("download_date")
    if isinstance(download_date, str) and download_date:
        parsed = date.fromisoformat(download_date)
        return datetime.combine(parsed, datetime.min.time(), tzinfo=UTC).isoformat()

    return datetime.now(tz=UTC).isoformat()


def _primary_file_info(manifest: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    files = manifest.get("files")
    if not isinstance(files, dict):
        raise StorageError("manifest does not contain a files object")

    for filename, info in sorted(files.items()):
        if str(filename).endswith(f".{PRIMARY_DATASET_FORMAT}"):
            if not isinstance(info, dict):
                raise StorageError(f"manifest file info is invalid for {filename}")
            return str(filename), info

    raise StorageError(f"manifest does not contain a {PRIMARY_DATASET_FORMAT} export")


def build_dataset_registration_metadata(
    *,
    manifest_path: Path,
    statistics_path: Path,
    version_dir: Path,
    status: DatasetStatus = DatasetStatus.ACTIVE,
) -> DatasetRegistrationMetadata:
    """Build the metadata-only Supabase record from manifest and statistics files."""
    manifest = _read_json_object(manifest_path)
    statistics = _read_json_object(statistics_path)

    dataset_name = str(manifest["dataset_name"])
    row_count = int(manifest["record_count"])
    if statistics.get("dataset_name") != dataset_name:
        raise StorageError(f"statistics dataset name does not match manifest for {dataset_name}")
    if int(statistics["record_count"]) != row_count:
        raise StorageError(f"statistics row count does not match manifest for {dataset_name}")

    filename, file_info = _primary_file_info(manifest)
    version = str(manifest["dataset_version"])
    storage_path = f"datasets/{dataset_name}/v{version}/{filename}"
    expected_export_path = version_dir / filename
    if not expected_export_path.is_file():
        raise StorageError(f"expected exported dataset file is missing: {expected_export_path}")

    return DatasetRegistrationMetadata(
        dataset_name=dataset_name,
        version=version,
        storage_path=storage_path,
        format=PRIMARY_DATASET_FORMAT,
        row_count=row_count,
        checksum=str(file_info["sha256"]),
        status=status.value,
        created_at=_created_at_from_manifest(manifest),
    )


def register_dataset(metadata: DatasetRegistrationMetadata) -> DatasetRegistrationMetadata:
    """Upsert one metadata-only dataset record into Supabase."""
    payload = metadata.to_payload()
    LOGGER.info(
        "registering dataset metadata: dataset=%s version=%s format=%s",
        metadata.dataset_name,
        metadata.version,
        metadata.format,
    )
    try:
        (
            get_supabase_client()
            .table("datasets")
            .upsert(cast(Any, payload), on_conflict="dataset_name,version,format")
            .execute()
        )
    except Exception as exc:
        LOGGER.exception(
            "failed to register dataset metadata: dataset=%s version=%s format=%s",
            metadata.dataset_name,
            metadata.version,
            metadata.format,
        )
        raise StorageError(
            f"failed to register dataset metadata for {metadata.dataset_name} "
            f"v{metadata.version}"
        ) from exc

    LOGGER.info(
        "registered dataset metadata: dataset=%s version=%s format=%s",
        metadata.dataset_name,
        metadata.version,
        metadata.format,
    )
    return metadata


def register_dataset_artifacts(
    *,
    manifest_path: Path,
    statistics_path: Path,
    version_dir: Path,
    status: DatasetStatus = DatasetStatus.ACTIVE,
) -> DatasetRegistrationMetadata:
    """Read generated metadata artifacts and upsert their Supabase registry row."""
    metadata = build_dataset_registration_metadata(
        manifest_path=manifest_path,
        statistics_path=statistics_path,
        version_dir=version_dir,
        status=status,
    )
    return register_dataset(metadata)


def build_registry(
    metadata_dir: Path = METADATA_DIR,
    declarations: Sequence[DatasetDeclaration] = DECLARED_DATASETS,
) -> tuple[RegistryEntry, ...]:
    """Build the registry by reading each declared dataset's manifest."""
    entries = []
    for declaration in declarations:
        manifest_path = metadata_dir / declaration.name / "manifest.json"
        if not manifest_path.is_file():
            raise StorageError(
                f"manifest not found for dataset {declaration.name!r}: {manifest_path}"
            )
        entries.append(_entry_from_manifest(declaration, manifest_path))
    return tuple(entries)


def get_dataset(registry: Sequence[RegistryEntry], name: str) -> RegistryEntry:
    """Return the entry named ``name``, or raise ``KeyError`` if absent."""
    for entry in registry:
        if entry.name == name:
            return entry
    raise KeyError(name)


def datasets_for_type(
    registry: Sequence[RegistryEntry], assessment_type: AssessmentType
) -> tuple[RegistryEntry, ...]:
    """Return all entries for one assessment type."""
    return tuple(entry for entry in registry if entry.assessment_type is assessment_type)


def active_datasets(registry: Sequence[RegistryEntry]) -> tuple[RegistryEntry, ...]:
    """Return all entries whose status is active."""
    return tuple(entry for entry in registry if entry.status is DatasetStatus.ACTIVE)
