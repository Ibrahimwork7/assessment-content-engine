"""Sudoku generation algorithm.

Pure puzzle-selection and candidate-loading for Sudoku. A playable dataset
puzzle matching a configurable clue count is chosen and confirmed to have a
unique solution before returning the existing ``SudokuPuzzle`` domain object.
Registry access, validation, and integrity checks are orchestrated by the
generator layer (``generation``); difficulty is not computed here.
"""

from __future__ import annotations

import csv
import random
from dataclasses import dataclass

from assessment_content_engine.core import DataValidationError
from assessment_content_engine.domain import SudokuPuzzle
from assessment_content_engine.domain.checks import ensure
from assessment_content_engine.domain.sudoku import GRID_SIZE, MIN_CLUES
from assessment_content_engine.registry import RegistryEntry

CELLS = GRID_SIZE * GRID_SIZE


@dataclass(frozen=True, slots=True)
class SudokuConfig:
    clue_count: int = 30
    pool_size: int = 200

    def __post_init__(self) -> None:
        ensure(self.clue_count >= MIN_CLUES, f"clue_count must be >= {MIN_CLUES}")
        ensure(self.clue_count <= CELLS, f"clue_count must be <= {CELLS}")
        ensure(self.pool_size >= 1, "pool_size must be >= 1")


def _to_grid(puzzle: str) -> tuple[tuple[int, ...], ...]:
    return tuple(
        tuple(int(ch) for ch in puzzle[row * GRID_SIZE : (row + 1) * GRID_SIZE])
        for row in range(GRID_SIZE)
    )


def _is_valid(board: list[list[int]], row: int, col: int, value: int) -> bool:
    for i in range(GRID_SIZE):
        if board[row][i] == value or board[i][col] == value:
            return False
    box_row, box_col = 3 * (row // 3), 3 * (col // 3)
    for r in range(box_row, box_row + 3):
        for c in range(box_col, box_col + 3):
            if board[r][c] == value:
                return False
    return True


def count_solutions(grid: tuple[tuple[int, ...], ...], limit: int = 2) -> int:
    """Count solutions of a Sudoku grid by backtracking, stopping at ``limit``."""
    board = [list(row) for row in grid]
    count = 0

    def solve() -> None:
        nonlocal count
        for row in range(GRID_SIZE):
            for col in range(GRID_SIZE):
                if board[row][col] == 0:
                    for value in range(1, 10):
                        if _is_valid(board, row, col, value):
                            board[row][col] = value
                            solve()
                            board[row][col] = 0
                            if count >= limit:
                                return
                    return
        count += 1

    solve()
    return count


def has_unique_solution(grid: tuple[tuple[int, ...], ...]) -> bool:
    return count_solutions(grid, limit=2) == 1


def load_sudoku_candidates(entry: RegistryEntry, clue_count: int, limit: int) -> list[str]:
    """Return up to ``limit`` dataset puzzles that have exactly ``clue_count`` clues."""
    csv_path = entry.version_dir / f"{entry.name}.csv"
    puzzles: list[str] = []
    with csv_path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if int(row["clue_count"]) == clue_count:
                puzzles.append(row["puzzle"])
                if len(puzzles) >= limit:
                    break
    return puzzles


def build_sudoku(puzzles: list[str], config: SudokuConfig, *, seed: int = 0) -> SudokuPuzzle:
    """Pick a puzzle with a unique solution from the candidates and return it."""
    rng = random.Random(seed)  # noqa: S311  # puzzle selection, not a cryptographic use
    order = list(range(len(puzzles)))
    rng.shuffle(order)
    for index in order:
        grid = _to_grid(puzzles[index])
        if has_unique_solution(grid):
            return SudokuPuzzle(grid)
    raise DataValidationError("no candidate sudoku puzzle had a unique solution")
