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
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from pathlib import Path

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
