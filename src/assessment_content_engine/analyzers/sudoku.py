"""Sudoku puzzle analysis and difficulty.

``analyze_sudoku`` measures a generated ``SudokuPuzzle`` into a ``SudokuStats``
dataclass; ``sudoku_difficulty`` maps those statistics to a ``Difficulty`` from
the puzzle's estimated solving complexity. Difficulty is derived from the
finished puzzle, never taken from a dataset.
"""

from __future__ import annotations

from dataclasses import dataclass
from statistics import mean, pstdev

from assessment_content_engine.domain import Difficulty, SudokuPuzzle
from assessment_content_engine.domain.sudoku import GRID_SIZE

CELLS = GRID_SIZE * GRID_SIZE


@dataclass(frozen=True, slots=True)
class SudokuStats:
    clue_count: int
    blank_cells: int
    row_balance: float
    column_balance: float
    box_balance: float
    candidate_density: float
    branching_factor: float
    estimated_solving_complexity: float


def _cell_candidates(grid: tuple[tuple[int, ...], ...], row: int, col: int) -> int:
    seen = set(grid[row])
    seen.update(grid[r][col] for r in range(GRID_SIZE))
    box_row, box_col = 3 * (row // 3), 3 * (col // 3)
    for r in range(box_row, box_row + 3):
        for c in range(box_col, box_col + 3):
            seen.add(grid[r][c])
    return 9 - len(seen - {0})


def _box_clue_counts(grid: tuple[tuple[int, ...], ...]) -> list[int]:
    counts = []
    for box_row in range(0, GRID_SIZE, 3):
        for box_col in range(0, GRID_SIZE, 3):
            counts.append(
                sum(
                    grid[r][c] != 0
                    for r in range(box_row, box_row + 3)
                    for c in range(box_col, box_col + 3)
                )
            )
    return counts


def analyze_sudoku(puzzle: SudokuPuzzle) -> SudokuStats:
    grid = puzzle.grid
    clue_count = puzzle.clue_count
    blank_cells = CELLS - clue_count

    clues_per_row = [sum(1 for cell in row if cell != 0) for row in grid]
    clues_per_col = [sum(1 for r in range(GRID_SIZE) if grid[r][c] != 0) for c in range(GRID_SIZE)]
    clues_per_box = _box_clue_counts(grid)

    candidates = [
        _cell_candidates(grid, r, c)
        for r in range(GRID_SIZE)
        for c in range(GRID_SIZE)
        if grid[r][c] == 0
    ]
    branching = round(mean(candidates), 2) if candidates else 0.0
    density = round(sum(candidates) / (blank_cells * 9), 4) if blank_cells else 0.0

    return SudokuStats(
        clue_count=clue_count,
        blank_cells=blank_cells,
        row_balance=round(pstdev(clues_per_row), 2),
        column_balance=round(pstdev(clues_per_col), 2),
        box_balance=round(pstdev(clues_per_box), 2),
        candidate_density=density,
        branching_factor=branching,
        estimated_solving_complexity=round(blank_cells * branching, 2),
    )


def sudoku_difficulty(stats: SudokuStats) -> Difficulty:
    """Score the puzzle's solving complexity and map the total to a difficulty band."""
    score = 0
    if stats.clue_count <= 25:
        score += 2
    elif stats.clue_count <= 32:
        score += 1
    if stats.branching_factor >= 3.0:
        score += 2
    elif stats.branching_factor >= 2.3:
        score += 1
    if stats.estimated_solving_complexity >= 200:
        score += 1
    if max(stats.row_balance, stats.column_balance, stats.box_balance) >= 1.5:
        score += 1

    if score <= 1:
        return Difficulty.EASY
    if score <= 3:
        return Difficulty.MEDIUM
    if score <= 5:
        return Difficulty.HARD
    return Difficulty.EXPERT
