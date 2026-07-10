"""Tests for the Sudoku generator."""

import pytest

from assessment_content_engine.core import DataValidationError
from assessment_content_engine.domain import SudokuPuzzle
from assessment_content_engine.generators.sudoku import (
    SudokuConfig,
    build_sudoku,
    count_solutions,
    generate_sudoku,
    has_unique_solution,
)

# A classic 30-clue puzzle with a single known solution.
PUZZLE = (
    "530070000"
    "600195000"
    "098000060"
    "800060003"
    "400803001"
    "700020006"
    "060000280"
    "000419005"
    "000080079"
)
SOLVED = (
    "534678912"
    "672195348"
    "198342567"
    "859761423"
    "426853791"
    "713924856"
    "961537284"
    "287419635"
    "345286179"
)


def _grid(puzzle: str) -> tuple[tuple[int, ...], ...]:
    return tuple(tuple(int(ch) for ch in puzzle[i : i + 9]) for i in range(0, 81, 9))


def test_config_validation() -> None:
    with pytest.raises(DataValidationError):
        SudokuConfig(clue_count=16)  # below the 17-clue minimum
    with pytest.raises(DataValidationError):
        SudokuConfig(clue_count=82)


def test_unique_solution_detection() -> None:
    assert has_unique_solution(_grid(PUZZLE))
    assert count_solutions(_grid(SOLVED)) == 1  # already solved
    empty = _grid("0" * 81)
    assert count_solutions(empty, limit=2) == 2  # many solutions, capped at 2


def test_build_selects_unique_puzzle() -> None:
    puzzle = build_sudoku([PUZZLE], SudokuConfig(clue_count=30), seed=1)
    assert isinstance(puzzle, SudokuPuzzle)  # domain validated on construction
    assert puzzle.clue_count == 30
    assert not hasattr(puzzle, "difficulty")  # puzzles no longer carry difficulty


def test_build_raises_when_no_unique_candidate() -> None:
    ambiguous = "0" * 81  # zero clues, not unique (and also below MIN, but count check first)
    with pytest.raises(DataValidationError):
        build_sudoku([ambiguous], SudokuConfig(clue_count=30), seed=0)


def test_build_is_deterministic_for_a_seed() -> None:
    first = build_sudoku([PUZZLE], SudokuConfig(clue_count=30), seed=5)
    second = build_sudoku([PUZZLE], SudokuConfig(clue_count=30), seed=5)
    assert first.grid == second.grid


def test_generate_from_real_dataset() -> None:
    from assessment_content_engine.registry import build_registry, get_dataset

    entry = get_dataset(build_registry(), "sudoku")
    if not (entry.version_dir / "sudoku.csv").is_file():
        pytest.skip("processed sudoku export not present")
    puzzle = generate_sudoku(SudokuConfig(clue_count=30), seed=1)
    assert isinstance(puzzle, SudokuPuzzle)
    assert puzzle.clue_count == 30
    assert has_unique_solution(puzzle.grid)
