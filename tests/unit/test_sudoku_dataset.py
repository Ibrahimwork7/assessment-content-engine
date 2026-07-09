"""Tests for the Sudoku dataset: row validation, registration, and exports.

The row-validation tests always run. The export tests read the processed files,
which are large and git-ignored; they skip when those files are not present.
"""

from pathlib import Path

import pandas as pd
import pytest

from assessment_content_engine.core import DataValidationError
from assessment_content_engine.registry import AssessmentType, build_registry, get_dataset
from assessment_content_engine.validation import validate_dataset, validate_sudoku_row

SOLVED = "534678912672195348198342567859761423426853791713924856961537284287419635345286179"
# A valid puzzle: the solved grid with 47 cells blanked (34 clues remain).
PUZZLE = "530070000600195000098000060800060003400803001700020006060000280000419005000080079"


def row(puzzle: str, solution: str, clue_count: int) -> dict[str, str]:
    return {"puzzle": puzzle, "solution": solution, "clue_count": str(clue_count)}


# --- Row validation ---


def test_valid_sudoku_row_accepted() -> None:
    validate_sudoku_row(row(PUZZLE, SOLVED, 81 - PUZZLE.count("0")))


def test_solution_with_blank_rejected() -> None:
    with pytest.raises(DataValidationError):
        validate_sudoku_row(row(PUZZLE, PUZZLE, 81 - PUZZLE.count("0")))


def test_wrong_length_puzzle_rejected() -> None:
    with pytest.raises(DataValidationError):
        validate_sudoku_row(row(PUZZLE[:-1], SOLVED, 34))


def test_clue_count_mismatch_rejected() -> None:
    actual = 81 - PUZZLE.count("0")
    with pytest.raises(DataValidationError):
        validate_sudoku_row(row(PUZZLE, SOLVED, actual + 1))


def test_too_few_clues_rejected() -> None:
    sparse = "1" + "0" * 80  # only 1 clue
    with pytest.raises(DataValidationError):
        validate_sudoku_row(row(sparse, SOLVED, 1))


def test_non_digit_puzzle_rejected() -> None:
    with pytest.raises(DataValidationError):
        validate_sudoku_row(row("X" + PUZZLE[1:], SOLVED, 34))


# --- Registration ---


def test_sudoku_is_registered_with_correct_type_and_license() -> None:
    entry = get_dataset(build_registry(), "sudoku")
    assert entry.assessment_type is AssessmentType.SUDOKU
    assert entry.license.name == "Apache-2.0"
    assert entry.record_count > 0


def test_committed_manifest_and_report_exist() -> None:
    entry = get_dataset(build_registry(), "sudoku")
    assert entry.manifest_path.is_file()
    assert (entry.manifest_path.parent / "cleaning_report.md").is_file()


# --- Exports (skip when the git-ignored processed files are absent) ---


def _require_exports(entry_name: str = "sudoku") -> Path:
    entry = get_dataset(build_registry(), entry_name)
    if not (entry.version_dir / f"{entry_name}.csv").is_file():
        pytest.skip(f"processed exports not present: {entry.version_dir}")
    return entry.version_dir


def test_csv_parquet_json_exports_exist() -> None:
    version_dir = _require_exports()
    for suffix in ("csv", "parquet", "json"):
        assert (version_dir / f"sudoku.{suffix}").is_file()


def test_parquet_is_valid_and_matches_manifest() -> None:
    version_dir = _require_exports()
    entry = get_dataset(build_registry(), "sudoku")
    frame = pd.read_parquet(version_dir / "sudoku.parquet")
    assert list(frame.columns) == ["puzzle", "solution", "clue_count"]
    assert len(frame) == entry.record_count


def test_sudoku_dataset_validates_clean() -> None:
    _require_exports()
    entry = get_dataset(build_registry(), "sudoku")
    summary = validate_dataset(entry)
    assert summary.invalid_records == 0, summary.errors[:5]
    assert summary.total_records == entry.record_count
