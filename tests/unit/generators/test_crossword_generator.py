"""Tests for the Crossword generator."""

import pytest

from assessment_content_engine.core import DataValidationError
from assessment_content_engine.domain import CrosswordPuzzle, Direction
from assessment_content_engine.generators.crossword import (
    CrosswordConfig,
    _can_place,
    build_crossword,
    generate_crossword,
)

# Interlocking answers that share letters, each with a clue.
CANDIDATES = [
    ("CAT", "A small feline"),
    ("CAR", "A road vehicle"),
    ("ARC", "A curve"),
    ("TON", "A large weight"),
    ("RAT", "A rodent"),
    ("NET", "Catches fish"),
    ("TAR", "Road surface"),
    ("ANT", "An insect"),
]


def test_config_validation() -> None:
    with pytest.raises(DataValidationError):
        CrosswordConfig(grid_size=3)
    with pytest.raises(DataValidationError):
        CrosswordConfig(word_count=0)


def test_can_place_respects_bounds_and_letters() -> None:
    occupied = {(2, 2): "C", (2, 3): "A", (2, 4): "T"}  # CAT across
    # TON down crossing the T at (2, 4): T(2,4) O(3,4) N(4,4).
    assert _can_place("TON", 2, 4, Direction.DOWN, occupied, 7, require_intersection=True)
    # A conflicting letter at the crossing is rejected.
    assert not _can_place("DOG", 0, 4, Direction.DOWN, occupied, 7, require_intersection=True)
    # Running off the grid is rejected.
    assert not _can_place("CATER", 2, 5, Direction.ACROSS, occupied, 7, require_intersection=False)


def test_build_produces_valid_interlocked_puzzle() -> None:
    puzzle = build_crossword(CANDIDATES, CrosswordConfig(grid_size=9, word_count=5), seed=1)
    assert isinstance(puzzle, CrosswordPuzzle)  # domain validated intersections + fit + uniqueness
    assert len(puzzle.clues) >= 2
    answers = [clue.answer for clue in puzzle.clues]
    assert len(answers) == len(set(answers))  # no duplicate answers
    # More than one word means at least one intersection exists (grid stays connected).
    assert any(clue.direction is Direction.DOWN for clue in puzzle.clues)


def test_duplicate_answers_are_not_placed_twice() -> None:
    puzzle = build_crossword(
        [("CAT", "clue a"), ("CAT", "clue b"), ("TON", "clue c")],
        CrosswordConfig(grid_size=9, word_count=5),
        seed=2,
    )
    answers = [clue.answer for clue in puzzle.clues]
    assert answers.count("CAT") <= 1


def test_generation_is_deterministic_for_a_seed() -> None:
    config = CrosswordConfig(grid_size=9, word_count=5)
    first = build_crossword(CANDIDATES, config, seed=3)
    second = build_crossword(CANDIDATES, config, seed=3)
    assert first.clues == second.clues


def test_generate_from_real_datasets() -> None:
    from assessment_content_engine.registry import build_registry, get_dataset

    answers = get_dataset(build_registry(), "crossword_answers")
    if not (answers.version_dir / "crossword_answers.csv").is_file():
        pytest.skip("processed crossword exports not present")
    puzzle = generate_crossword(CrosswordConfig(grid_size=13, word_count=8), seed=1)
    assert isinstance(puzzle, CrosswordPuzzle)
    assert len(puzzle.clues) >= 2
