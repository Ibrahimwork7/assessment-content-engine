"""Tests for the Sudoku domain model."""

import pytest

from assessment_content_engine.core import DataValidationError
from assessment_content_engine.domain import Difficulty, SudokuPuzzle

# A row pattern that yields 81 filled cells (fully solved grid = 81 clues).
_FULL_ROW = (1, 2, 3, 4, 5, 6, 7, 8, 9)
FULL_GRID = tuple(_FULL_ROW for _ in range(9))


def blank_out(grid: tuple[tuple[int, ...], ...], count: int) -> tuple[tuple[int, ...], ...]:
    """Return a copy of ``grid`` with the first ``count`` cells set to 0."""
    flat = [cell for row in grid for cell in row]
    for i in range(count):
        flat[i] = 0
    return tuple(tuple(flat[r * 9 : r * 9 + 9]) for r in range(9))


def test_valid_puzzle_reports_clue_count() -> None:
    puzzle = SudokuPuzzle(FULL_GRID, Difficulty.EASY)
    assert puzzle.clue_count == 81
    assert puzzle.difficulty is Difficulty.EASY


def test_puzzle_at_minimum_clues_is_allowed() -> None:
    grid = blank_out(FULL_GRID, 81 - 17)  # leave exactly 17 clues
    assert SudokuPuzzle(grid, Difficulty.HARD).clue_count == 17


def test_too_few_clues_rejected() -> None:
    grid = blank_out(FULL_GRID, 81 - 16)  # only 16 clues
    with pytest.raises(DataValidationError):
        SudokuPuzzle(grid, Difficulty.EXPERT)


def test_wrong_row_count_rejected() -> None:
    with pytest.raises(DataValidationError):
        SudokuPuzzle(FULL_GRID[:8], Difficulty.EASY)


def test_wrong_column_count_rejected() -> None:
    bad = (FULL_GRID[0][:8],) + FULL_GRID[1:]
    with pytest.raises(DataValidationError):
        SudokuPuzzle(bad, Difficulty.EASY)


def test_out_of_range_cell_rejected() -> None:
    bad = ((10, 2, 3, 4, 5, 6, 7, 8, 9),) + FULL_GRID[1:]
    with pytest.raises(DataValidationError):
        SudokuPuzzle(bad, Difficulty.EASY)
