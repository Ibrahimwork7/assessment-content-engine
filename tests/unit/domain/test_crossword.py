"""Tests for the Crossword domain model."""

import pytest

from assessment_content_engine.core import DataValidationError
from assessment_content_engine.domain import CrosswordClue, CrosswordPuzzle, Direction


def clue(
    number: int, direction: Direction, answer: str, row: int, col: int
) -> CrosswordClue:
    return CrosswordClue(number, direction, f"Clue for {answer}", answer, row, col)


def test_clue_reports_length_and_cells() -> None:
    across = clue(1, Direction.ACROSS, "CAT", 0, 0)
    assert across.length == 3
    assert across.cells() == [(0, 0), (0, 1), (0, 2)]
    down = clue(1, Direction.DOWN, "CAT", 0, 0)
    assert down.cells() == [(0, 0), (1, 0), (2, 0)]


def test_intersecting_clues_accepted() -> None:
    # CAT across and COT down share the C at (0, 0).
    across = clue(1, Direction.ACROSS, "CAT", 0, 0)
    down = clue(1, Direction.DOWN, "COT", 0, 0)
    puzzle = CrosswordPuzzle(rows=3, cols=3, clues=(across, down))
    assert len(puzzle.clues) == 2


def test_intersection_conflict_rejected() -> None:
    # DOG down starts with D at (0, 0) but CAT across needs C there.
    across = clue(1, Direction.ACROSS, "CAT", 0, 0)
    down = clue(1, Direction.DOWN, "DOG", 0, 0)
    with pytest.raises(DataValidationError):
        CrosswordPuzzle(rows=3, cols=3, clues=(across, down))


def test_answer_running_off_grid_rejected() -> None:
    across = clue(1, Direction.ACROSS, "CAT", 0, 1)  # needs cols 1,2,3 on a 3-wide grid
    with pytest.raises(DataValidationError):
        CrosswordPuzzle(rows=3, cols=3, clues=(across,))


def test_duplicate_answers_rejected() -> None:
    a = clue(1, Direction.ACROSS, "CAT", 0, 0)
    b = clue(2, Direction.DOWN, "CAT", 0, 0)
    with pytest.raises(DataValidationError):
        CrosswordPuzzle(rows=3, cols=3, clues=(a, b))


def test_lowercase_answer_rejected() -> None:
    with pytest.raises(DataValidationError):
        clue(1, Direction.ACROSS, "cat", 0, 0)


def test_single_letter_answer_rejected() -> None:
    with pytest.raises(DataValidationError):
        clue(1, Direction.ACROSS, "A", 0, 0)


def test_empty_clue_text_rejected() -> None:
    with pytest.raises(DataValidationError):
        CrosswordClue(1, Direction.ACROSS, "   ", "CAT", 0, 0)
