"""Word Search domain model.

A puzzle is a rectangular grid of single uppercase letters plus the placements
of the words hidden in it. A placement's direction is a (d_row, d_col) step,
each in {-1, 0, 1} and not both zero, which covers all eight directions.
"""

from __future__ import annotations

from dataclasses import dataclass

from assessment_content_engine.domain.checks import ensure, is_ascii_upper


@dataclass(frozen=True, slots=True)
class WordPlacement:
    """One word placed in the grid at (row, col), stepping by (d_row, d_col)."""

    word: str
    row: int
    col: int
    d_row: int
    d_col: int

    def __post_init__(self) -> None:
        ensure(is_ascii_upper(self.word), "placed word must be uppercase letters")
        ensure(self.row >= 0 and self.col >= 0, "placement coordinates must not be negative")
        ensure(
            self.d_row in (-1, 0, 1) and self.d_col in (-1, 0, 1),
            "direction steps must be -1, 0, or 1",
        )
        ensure(not (self.d_row == 0 and self.d_col == 0), "placement must have a direction")


@dataclass(frozen=True, slots=True)
class WordSearchPuzzle:
    """A rectangular letter grid and the placements of its hidden words."""

    grid: tuple[tuple[str, ...], ...]
    words: tuple[WordPlacement, ...]

    def __post_init__(self) -> None:
        rows = len(self.grid)
        ensure(rows >= 1, "word search grid must have at least one row")
        cols = len(self.grid[0])
        ensure(cols >= 1, "word search grid must have at least one column")
        for row in self.grid:
            ensure(len(row) == cols, "word search grid must be rectangular")
            for cell in row:
                ensure(
                    len(cell) == 1 and is_ascii_upper(cell),
                    "grid cells must be single uppercase letters",
                )

        placed = [placement.word for placement in self.words]
        ensure(len(placed) == len(set(placed)), "word search must not contain duplicate words")
        for placement in self.words:
            self._check_placement(placement, rows, cols)

    def _check_placement(self, placement: WordPlacement, rows: int, cols: int) -> None:
        last = len(placement.word) - 1
        end_row = placement.row + placement.d_row * last
        end_col = placement.col + placement.d_col * last
        fits = (
            placement.row < rows
            and placement.col < cols
            and 0 <= end_row < rows
            and 0 <= end_col < cols
        )
        ensure(fits, f"word {placement.word!r} does not fit in the grid")
        for index, letter in enumerate(placement.word):
            grid_row = placement.row + placement.d_row * index
            grid_col = placement.col + placement.d_col * index
            ensure(
                self.grid[grid_row][grid_col] == letter,
                f"word {placement.word!r} does not match the grid letters",
            )
