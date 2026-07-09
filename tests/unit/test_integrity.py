"""Tests for dataset integrity verification."""

import hashlib
import json
from pathlib import Path

import pytest

from assessment_content_engine.integrity import (
    verify_all_datasets,
    verify_artifacts,
)
from assessment_content_engine.registry import build_registry

DATA_FILES = {
    "demo.csv": b"puzzle,clue_count\n000,0\n",
    "demo.parquet": b"PAR1-fake-bytes",
    "demo.json": b"[]\n",
}


def build_dataset(tmp_path: Path) -> tuple[Path, Path]:
    """Create a realistic version dir and metadata dir with matching artifacts."""
    version_dir = tmp_path / "processed" / "demo" / "v1.0.0"
    metadata_dir = tmp_path / "metadata" / "demo"
    version_dir.mkdir(parents=True)
    metadata_dir.mkdir(parents=True)

    files_manifest = {}
    for name, content in DATA_FILES.items():
        (version_dir / name).write_bytes(content)
        files_manifest[name] = {
            "sha256": hashlib.sha256(content).hexdigest(),
            "bytes": len(content),
        }

    manifest_text = json.dumps({"dataset_name": "demo", "files": files_manifest}) + "\n"
    statistics_text = json.dumps({"dataset_name": "demo", "record_count": 1}) + "\n"
    report_text = "# Cleaning Report — demo\n"
    for target in (version_dir, metadata_dir):
        (target / "manifest.json").write_text(manifest_text, encoding="utf-8", newline="\n")
        (target / "statistics.json").write_text(statistics_text, encoding="utf-8", newline="\n")
        (target / "cleaning_report.md").write_text(report_text, encoding="utf-8", newline="\n")
    return version_dir, metadata_dir


def test_intact_dataset_verifies_ok(tmp_path: Path) -> None:
    version_dir, metadata_dir = build_dataset(tmp_path)
    report = verify_artifacts(version_dir, metadata_dir)
    assert report.ok
    assert report.checked == 6  # 3 data files + 3 metadata files
    assert report.failures == ()


def test_missing_data_file_is_reported(tmp_path: Path) -> None:
    version_dir, metadata_dir = build_dataset(tmp_path)
    (version_dir / "demo.parquet").unlink()
    report = verify_artifacts(version_dir, metadata_dir)
    assert not report.ok
    assert [(f.path.name, f.reason) for f in report.failures] == [("demo.parquet", "missing")]


def test_tampered_data_file_is_reported(tmp_path: Path) -> None:
    version_dir, metadata_dir = build_dataset(tmp_path)
    (version_dir / "demo.csv").write_bytes(b"puzzle,clue_count\n999,9\n")  # changed content
    report = verify_artifacts(version_dir, metadata_dir)
    assert [(f.path.name, f.reason) for f in report.failures] == [("demo.csv", "checksum mismatch")]


def test_tampered_metadata_file_is_reported(tmp_path: Path) -> None:
    version_dir, metadata_dir = build_dataset(tmp_path)
    (version_dir / "statistics.json").write_text("{}\n", encoding="utf-8", newline="\n")
    report = verify_artifacts(version_dir, metadata_dir)
    assert [(f.path.name, f.reason) for f in report.failures] == [
        ("statistics.json", "checksum mismatch")
    ]


def test_all_failures_reported_in_one_pass(tmp_path: Path) -> None:
    version_dir, metadata_dir = build_dataset(tmp_path)
    (version_dir / "demo.parquet").unlink()
    (version_dir / "demo.csv").write_bytes(b"tampered\n")
    (version_dir / "cleaning_report.md").write_text("changed\n", encoding="utf-8", newline="\n")
    report = verify_artifacts(version_dir, metadata_dir)
    assert len(report.failures) == 3
    assert report.checked == 6


def test_verify_all_datasets_on_real_artifacts() -> None:
    registry = build_registry()
    if not (registry[0].version_dir / f"{registry[0].name}.csv").is_file():
        pytest.skip("processed exports not present")
    report = verify_all_datasets()
    assert report.ok, [f"{f.path}: {f.reason}" for f in report.failures]
    assert report.checked == 6 * len(registry)  # every active dataset, six artifacts each
