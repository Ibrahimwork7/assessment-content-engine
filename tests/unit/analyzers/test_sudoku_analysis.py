"""Tests for Sudoku puzzle analysis and difficulty."""

from assessment_content_engine.analyzers.sudoku import (
    SudokuStats,
    analyze_sudoku,
    sudoku_difficulty,
)
from assessment_content_engine.domain import Difficulty, SudokuPuzzle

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


def _grid(puzzle: str) -> tuple[tuple[int, ...], ...]:
    return tuple(tuple(int(ch) for ch in puzzle[i : i + 9]) for i in range(0, 81, 9))


def test_basic_counts() -> None:
    stats = analyze_sudoku(SudokuPuzzle(_grid(PUZZLE)))
    assert stats.clue_count == 30
    assert stats.blank_cells == 51
    assert stats.branching_factor > 0
    assert 0.0 <= stats.candidate_density <= 1.0
    assert stats.estimated_solving_complexity > 0


def test_balance_zero_for_even_distribution() -> None:
    # A full solved grid has 9 clues in every row/column/box -> perfectly balanced.
    solved = (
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
    stats = analyze_sudoku(SudokuPuzzle(_grid(solved)))
    assert stats.row_balance == 0.0
    assert stats.column_balance == 0.0
    assert stats.box_balance == 0.0
    assert stats.blank_cells == 0
    assert stats.branching_factor == 0.0  # nothing to solve


def _stats(**overrides: object) -> SudokuStats:
    base: dict[str, object] = dict(
        clue_count=30,
        blank_cells=51,
        row_balance=0.0,
        column_balance=0.0,
        box_balance=0.0,
        candidate_density=0.0,
        branching_factor=0.0,
        estimated_solving_complexity=0.0,
    )
    base.update(overrides)
    return SudokuStats(**base)  # type: ignore[arg-type]


def test_difficulty_bands() -> None:
    easy = _stats(clue_count=40, branching_factor=1.5)
    assert sudoku_difficulty(easy) is Difficulty.EASY
    hard = _stats(
        clue_count=20,
        branching_factor=3.2,
        estimated_solving_complexity=250.0,
        row_balance=2.0,
    )
    assert sudoku_difficulty(hard) is Difficulty.EXPERT
