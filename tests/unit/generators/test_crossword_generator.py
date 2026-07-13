"""Tests for the Crossword generator."""

import pytest

from assessment_content_engine.core import DataValidationError
from assessment_content_engine.domain import CrosswordPuzzle, Direction
from assessment_content_engine.generators.crossword import (
    CrosswordConfig,
    _can_place,
    build_crossword,
    rank_crossword_candidates,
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


def test_candidate_ranking_scales_vocabulary_with_grid_size() -> None:
    candidates = [
        ("CAT", "Common pet"),
        ("PLANET", "World orbiting a star"),
        ("ELEPHANT", "Large land mammal with a trunk"),
        ("LEXICOGRAPHICAL", "Relating to dictionary compilation practices"),
    ]

    easy = rank_crossword_candidates(candidates, CrosswordConfig(grid_size=9))
    medium = rank_crossword_candidates(candidates, CrosswordConfig(grid_size=11))
    expert = rank_crossword_candidates(candidates, CrosswordConfig(grid_size=15))

    assert easy[0][0] == "CAT"
    assert medium[0][0] == "PLANET"
    assert expert[0][0] == "LEXICOGRAPHICAL"


def test_candidate_ranking_varies_answer_lengths_within_each_level() -> None:
    candidates = [
        ("CAT", "Common pet"),
        ("DOG", "Common pet that barks"),
        ("PLAY", "Take part in a game"),
        ("FALL", "Season after summer"),
        ("APPLE", "Common fruit"),
        ("HOUSE", "A place where people live"),
        ("PLANET", "World orbiting a star"),
        ("MARKET", "Place where goods are sold"),
    ]

    for grid_size in (9, 11, 13, 15):
        ranked = rank_crossword_candidates(
            candidates,
            CrosswordConfig(grid_size=grid_size),
        )
        first_lengths = {len(answer) for answer, _clue in ranked[:4]}
        assert len(first_lengths) >= 3


def test_build_prefers_mixed_answer_lengths_when_available() -> None:
    candidates = [
        ("CAT", "Common pet"),
        ("CART", "Wheeled carrier"),
        ("TRACE", "Follow a path"),
        ("REACT", "Respond to something"),
        ("ART", "Creative work"),
        ("TART", "Having a sharp sour taste"),
    ]

    puzzle = build_crossword(
        candidates,
        CrosswordConfig(grid_size=9, word_count=4),
        seed=4,
    )

    assert len({clue.length for clue in puzzle.clues}) >= 2
