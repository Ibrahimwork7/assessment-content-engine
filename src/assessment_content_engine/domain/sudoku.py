"""Sudoku domain model.

A puzzle carries its grid only. Difficulty is computed by the Sudoku analyzer
after generation and attached by the generator layer, never stored here — this
keeps all three puzzle types consistent.
"""

from __future__ import annotations

from dataclasses import dataclass

from assessment_content_engine.domain.checks import ensure

GRID_SIZE = 9
MIN_CLUES = 17  # fewest givens a 9x9 puzzle can have and still be uniquely solvable


@dataclass(frozen=True, slots=True)
class SudokuPuzzle:
    """A 9x9 Sudoku puzzle. Cells hold 1-9, or 0 for a blank."""

    grid: tuple[tuple[int, ...], ...]

    def __post_init__(self) -> None:
        ensure(len(self.grid) == GRID_SIZE, f"sudoku grid must have {GRID_SIZE} rows")
        for row in self.grid:
            ensure(len(row) == GRID_SIZE, f"each sudoku row must have {GRID_SIZE} cells")
            for cell in row:
                ensure(0 <= cell <= 9, "sudoku cells must be 0-9 (0 = blank)")
        ensure(self.clue_count >= MIN_CLUES, f"sudoku must have at least {MIN_CLUES} clues")

    @property
    def clue_count(self) -> int:
        """Number of filled (non-blank) cells."""
        return sum(1 for row in self.grid for cell in row if cell != 0)
