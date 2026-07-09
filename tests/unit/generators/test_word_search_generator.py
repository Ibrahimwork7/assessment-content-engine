"""Tests for the Word Search generator."""

import pytest

from assessment_content_engine.core import DataValidationError
from assessment_content_engine.domain import WordSearchPuzzle
from assessment_content_engine.generators.word_search import (
    DIRECTIONS,
    WordSearchConfig,
    build_word_search,
    generate_word_search,
)

WORDS = ["CAT", "DOG", "BIRD", "FISH", "SNAKE", "TIGER", "LION", "BEAR", "WOLF", "MOUSE"]


def test_config_validation() -> None:
    with pytest.raises(DataValidationError):
        WordSearchConfig(grid_size=2)
    with pytest.raises(DataValidationError):
        WordSearchConfig(word_count=0)


def test_eight_directions_available() -> None:
    assert len(DIRECTIONS) == 8
    assert (0, 0) not in DIRECTIONS


def test_build_returns_valid_puzzle() -> None:
    config = WordSearchConfig(grid_size=12, word_count=8)
    puzzle = build_word_search(WORDS, config, seed=1)
    assert isinstance(puzzle, WordSearchPuzzle)  # domain validation passed on construction
    assert len(puzzle.grid) == 12
    assert all(len(row) == 12 for row in puzzle.grid)
    assert 1 <= len(puzzle.words) <= 8


def test_grid_is_fully_filled_with_uppercase_letters() -> None:
    puzzle = build_word_search(WORDS, WordSearchConfig(grid_size=10, word_count=5), seed=2)
    for row in puzzle.grid:
        for cell in row:
            assert len(cell) == 1 and cell.isupper() and cell.isalpha()


def test_placed_words_actually_appear_in_grid() -> None:
    puzzle = build_word_search(WORDS, WordSearchConfig(grid_size=12, word_count=8), seed=3)
    for placement in puzzle.words:
        for i, letter in enumerate(placement.word):
            r = placement.row + placement.d_row * i
            c = placement.col + placement.d_col * i
            assert puzzle.grid[r][c] == letter


def test_no_duplicate_placed_words() -> None:
    puzzle = build_word_search(WORDS + WORDS, WordSearchConfig(grid_size=12, word_count=10), seed=4)
    placed = [p.word for p in puzzle.words]
    assert len(placed) == len(set(placed))


def test_generation_is_deterministic_for_a_seed() -> None:
    config = WordSearchConfig(grid_size=11, word_count=6)
    first = build_word_search(WORDS, config, seed=7)
    second = build_word_search(WORDS, config, seed=7)
    assert first.grid == second.grid
    assert first.words == second.words


def test_words_longer_than_grid_are_skipped() -> None:
    puzzle = build_word_search(["ELEPHANT"], WordSearchConfig(grid_size=5, word_count=1), seed=0)
    assert puzzle.words == ()  # ELEPHANT (8) cannot fit a 5x5 grid


def test_only_matching_letters_may_overlap() -> None:
    # Force many placements into a small grid; the domain object still validates,
    # which guarantees every overlap shared identical letters.
    puzzle = build_word_search(WORDS, WordSearchConfig(grid_size=6, word_count=10), seed=5)
    assert isinstance(puzzle, WordSearchPuzzle)


def test_generate_from_real_dataset() -> None:
    from assessment_content_engine.registry import build_registry, get_dataset

    entry = get_dataset(build_registry(), "word_search")
    if not (entry.version_dir / "word_search.csv").is_file():
        pytest.skip("processed word_search export not present")
    puzzle = generate_word_search(WordSearchConfig(grid_size=15, word_count=12), seed=1)
    assert isinstance(puzzle, WordSearchPuzzle)
    assert len(puzzle.grid) == 15
    assert len(puzzle.words) >= 1
