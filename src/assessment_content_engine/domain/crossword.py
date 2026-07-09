"""Crossword domain model.

A puzzle is a set of numbered Across/Down clues on a grid of a given size.
Each clue knows its answer and starting cell; the puzzle checks that every
answer fits, that answers are unique, and that crossing answers agree on the
letters in their shared cells.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from assessment_content_engine.domain.checks import ensure, is_ascii_upper


class Direction(StrEnum):
    ACROSS = "across"
    DOWN = "down"


@dataclass(frozen=True, slots=True)
class CrosswordClue:
    """A single clue with its answer and starting coordinates."""

    number: int
    direction: Direction
    text: str
    answer: str
    row: int
    col: int

    def __post_init__(self) -> None:
        ensure(self.number >= 1, "clue number must be >= 1")
        ensure(self.text.strip(), "clue text must not be empty")
        ensure(is_ascii_upper(self.answer), "answer must be uppercase letters")
        ensure(len(self.answer) >= 2, "answer must be at least 2 letters")
        ensure(self.row >= 0 and self.col >= 0, "clue coordinates must not be negative")

    @property
    def length(self) -> int:
        return len(self.answer)

    def cells(self) -> list[tuple[int, int]]:
        """The (row, col) cells this answer occupies, in order."""
        if self.direction is Direction.ACROSS:
            return [(self.row, self.col + i) for i in range(self.length)]
        return [(self.row + i, self.col) for i in range(self.length)]


@dataclass(frozen=True, slots=True)
class CrosswordPuzzle:
    """A crossword grid of ``rows`` x ``cols`` cells and its clues."""

    rows: int
    cols: int
    clues: tuple[CrosswordClue, ...]

    def __post_init__(self) -> None:
        ensure(self.rows >= 1 and self.cols >= 1, "crossword dimensions must be positive")
        ensure(self.clues, "crossword must have at least one clue")

        answers = [clue.answer for clue in self.clues]
        ensure(len(answers) == len(set(answers)), "crossword must not contain duplicate answers")

        letters: dict[tuple[int, int], str] = {}
        for clue in self.clues:
            for (row, col), letter in zip(clue.cells(), clue.answer, strict=True):
                ensure(
                    0 <= row < self.rows and 0 <= col < self.cols,
                    f"clue {clue.number} {clue.direction} does not fit in the grid",
                )
                existing = letters.get((row, col))
                ensure(
                    existing is None or existing == letter,
                    f"intersection conflict at ({row}, {col})",
                )
                letters[(row, col)] = letter
