"""Tests for the Word Search domain model."""

import pytest

from assessment_content_engine.core import DataValidationError
from assessment_content_engine.domain import WordPlacement, WordSearchPuzzle

# 3x3 grid used across the tests:
#   C A T
#   O X X
#   W X X
GRID = (
    ("C", "A", "T"),
    ("O", "X", "X"),
    ("W", "X", "X"),
)


def test_valid_placements_accepted() -> None:
    cat = WordPlacement("CAT", row=0, col=0, d_row=0, d_col=1)  # across
    cow = WordPlacement("COW", row=0, col=0, d_row=1, d_col=0)  # down
    puzzle = WordSearchPuzzle(GRID, (cat, cow))
    assert len(puzzle.words) == 2


def test_placement_requires_a_direction() -> None:
    with pytest.raises(DataValidationError):
        WordPlacement("CAT", row=0, col=0, d_row=0, d_col=0)


def test_lowercase_word_rejected() -> None:
    with pytest.raises(DataValidationError):
        WordPlacement("cat", row=0, col=0, d_row=0, d_col=1)


def test_word_running_off_grid_rejected() -> None:
    off = WordPlacement("CATS", row=0, col=0, d_row=0, d_col=1)  # length 4 on a 3-wide grid
    with pytest.raises(DataValidationError):
        WordSearchPuzzle(GRID, (off,))


def test_word_not_matching_grid_letters_rejected() -> None:
    wrong = WordPlacement("CAR", row=0, col=0, d_row=0, d_col=1)  # grid says C A T
    with pytest.raises(DataValidationError):
        WordSearchPuzzle(GRID, (wrong,))


def test_duplicate_words_rejected() -> None:
    cat = WordPlacement("CAT", row=0, col=0, d_row=0, d_col=1)
    with pytest.raises(DataValidationError):
        WordSearchPuzzle(GRID, (cat, cat))


def test_non_rectangular_grid_rejected() -> None:
    ragged = (("C", "A", "T"), ("O", "X"))
    with pytest.raises(DataValidationError):
        WordSearchPuzzle(ragged, ())


def test_multi_character_cell_rejected() -> None:
    bad = (("CA", "A", "T"), ("O", "X", "X"), ("W", "X", "X"))
    with pytest.raises(DataValidationError):
        WordSearchPuzzle(bad, ())
