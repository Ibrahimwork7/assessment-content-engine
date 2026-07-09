"""Dataset integrity verification.

Confirms that a dataset's generated artifacts are present and unchanged. It
never raises on a bad file; it returns an ``IntegrityReport`` listing every
failure so all problems can be fixed in one pass.

For each dataset six artifacts are checked:
- the three exported data files (parquet, csv, json), against the SHA-256
  values recorded in ``manifest.json``;
- the three generated metadata files (manifest.json, statistics.json,
  cleaning_report.md), by matching the version-directory copy against the
  committed ``data/metadata/<name>/`` copy that is their source of truth.

Raw datasets are intentionally not verified: they are external inputs, are
git-ignored, and sit outside the integrity guarantee.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from assessment_content_engine.core import hash_file
from assessment_content_engine.registry import (
    RegistryEntry,
    active_datasets,
    build_registry,
)

METADATA_FILES = ("manifest.json", "statistics.json", "cleaning_report.md")


@dataclass(frozen=True, slots=True)
class FileFailure:
    path: Path
    reason: str  # "missing" or "checksum mismatch"


@dataclass(frozen=True, slots=True)
class IntegrityReport:
    checked: int
    failures: tuple[FileFailure, ...]

    @property
    def ok(self) -> bool:
        return not self.failures


def _check_recorded_hash(path: Path, expected_sha256: str) -> FileFailure | None:
    if not path.is_file():
        return FileFailure(path, "missing")
    if hash_file(path) != expected_sha256:
        return FileFailure(path, "checksum mismatch")
    return None


def _check_matches_reference(path: Path, reference: Path) -> FileFailure | None:
    if not path.is_file():
        return FileFailure(path, "missing")
    if not reference.is_file():
        return FileFailure(reference, "missing")
    if hash_file(path) != hash_file(reference):
        return FileFailure(path, "checksum mismatch")
    return None


def verify_artifacts(version_dir: Path, metadata_dir: Path) -> IntegrityReport:
    """Verify one dataset's artifacts given its export and metadata directories."""
    manifest = json.loads((metadata_dir / "manifest.json").read_text(encoding="utf-8"))

    checked = 0
    failures: list[FileFailure] = []

    for filename, info in sorted(manifest["files"].items()):
        checked += 1
        failure = _check_recorded_hash(version_dir / filename, info["sha256"])
        if failure is not None:
            failures.append(failure)

    for filename in METADATA_FILES:
        checked += 1
        failure = _check_matches_reference(version_dir / filename, metadata_dir / filename)
        if failure is not None:
            failures.append(failure)

    return IntegrityReport(checked, tuple(failures))


def verify_dataset(entry: RegistryEntry) -> IntegrityReport:
    """Verify a single registered dataset's artifacts."""
    return verify_artifacts(entry.version_dir, entry.manifest_path.parent)


def verify_all_datasets() -> IntegrityReport:
    """Verify every active dataset in the registry and return one overall report."""
    checked = 0
    failures: list[FileFailure] = []
    for entry in active_datasets(build_registry()):
        report = verify_dataset(entry)
        checked += report.checked
        failures.extend(report.failures)
    return IntegrityReport(checked, tuple(failures))
