"""Shared export helpers for the dataset preparation scripts.

Each cleaning script builds a pandas DataFrame and calls ``export_dataset`` to
produce the versioned production outputs:

    data/processed/<name>/v<version>/
        <name>.parquet  <name>.csv  <name>.json
        manifest.json   cleaning_report.md

The manifest and cleaning report are also written to ``data/metadata/<name>/``,
which is committed to git (``data/processed/`` is intentionally untracked).
"""

from __future__ import annotations

import hashlib
import json
from importlib.metadata import version as package_version
from pathlib import Path

import pandas as pd
from dataset_analysis import compute_statistics

from assessment_content_engine.core import IntegrityError
from assessment_content_engine.integrity import verify_artifacts
from assessment_content_engine.registry import register_dataset_artifacts

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
METADATA_DIR = PROJECT_ROOT / "data" / "metadata"

SCHEMA_VERSION = "1.0.0"


def sha256_of(path: Path) -> str:
    """Return the SHA-256 hex digest of a file, streamed in constant memory."""
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def export_dataset(
    frame: pd.DataFrame,
    *,
    name: str,
    version: str,
    manifest_fields: dict[str, object],
    report_markdown: str,
) -> Path:
    """Write the versioned Parquet/CSV/JSON outputs, manifest, and cleaning report.

    ``manifest_fields`` carries the per-dataset facts (source, license, download
    date, cleaning statistics); this function adds the structural fields
    (versions, columns, per-file hashes and sizes, writer versions).
    Returns the version directory.
    """
    out_dir = PROCESSED_DIR / name / f"v{version}"
    out_dir.mkdir(parents=True, exist_ok=True)

    data_files = {
        "parquet": out_dir / f"{name}.parquet",
        "csv": out_dir / f"{name}.csv",
        "json": out_dir / f"{name}.json",
    }
    frame.to_parquet(data_files["parquet"], engine="pyarrow", index=False)
    frame.to_csv(data_files["csv"], index=False, lineterminator="\n", encoding="utf-8")
    frame.to_json(data_files["json"], orient="records", indent=2, force_ascii=False)

    manifest: dict[str, object] = {
        "dataset_name": name,
        "dataset_version": version,
        "schema_version": SCHEMA_VERSION,
        "record_count": int(len(frame)),
        "columns": [str(column) for column in frame.columns],
        "files": {
            path.name: {"sha256": sha256_of(path), "bytes": path.stat().st_size}
            for path in data_files.values()
        },
        "writer_versions": {
            "pandas": package_version("pandas"),
            "pyarrow": package_version("pyarrow"),
        },
        **manifest_fields,
    }
    manifest_text = json.dumps(manifest, indent=2, sort_keys=True) + "\n"

    statistics = compute_statistics(frame, name)
    statistics_text = json.dumps(statistics, indent=2, sort_keys=True) + "\n"

    docs_dir = METADATA_DIR / name
    docs_dir.mkdir(parents=True, exist_ok=True)
    for target in (out_dir, docs_dir):
        (target / "manifest.json").write_text(manifest_text, encoding="utf-8", newline="\n")
        (target / "statistics.json").write_text(statistics_text, encoding="utf-8", newline="\n")
        (target / "cleaning_report.md").write_text(
            report_markdown, encoding="utf-8", newline="\n"
        )
    integrity_report = verify_artifacts(out_dir, docs_dir)
    if not integrity_report.ok:
        failures = ", ".join(
            f"{failure.path}: {failure.reason}" for failure in integrity_report.failures
        )
        raise IntegrityError(f"{name} failed post-export integrity verification: {failures}")

    register_dataset_artifacts(
        manifest_path=docs_dir / "manifest.json",
        statistics_path=docs_dir / "statistics.json",
        version_dir=out_dir,
    )
    return out_dir
