"""Tests for Word Search puzzle analysis and difficulty."""

from assessment_content_engine.analyzers.word_search import (
    WordSearchStats,
    analyze_word_search,
    word_search_difficulty,
)
from assessment_content_engine.domain import Difficulty, WordPlacement, WordSearchPuzzle

# CAT across and COT down, crossing at (0, 0):
#   C A T
#   O X X
#   T X X
CROSSED = WordSearchPuzzle(
    grid=(("C", "A", "T"), ("O", "X", "X"), ("T", "X", "X")),
    words=(
        WordPlacement("CAT", 0, 0, 0, 1),
        WordPlacement("COT", 0, 0, 1, 0),
    ),
)


def test_basic_counts_and_overlap() -> None:
    stats = analyze_word_search(CROSSED)
    assert stats.grid_size == 3
    assert stats.word_count == 2
    assert stats.average_word_length == 3.0
    assert stats.overlap_count == 1  # only cell (0, 0) is shared
    assert stats.overlap_percentage == 20.0  # 1 of 5 covered cells
    assert stats.hidden_letter_density == round(5 / 9 * 100, 2)
    assert stats.diagonal_words == 0
    assert stats.backward_words == 0


def test_backward_word_detected() -> None:
    # Grid "T A C"; CAT placed right-to-left reads C(0,2) A(0,1) T(0,0).
    puzzle = WordSearchPuzzle(
        grid=(("T", "A", "C"),),
        words=(WordPlacement("CAT", 0, 2, 0, -1),),
    )
    stats = analyze_word_search(puzzle)
    assert stats.backward_words == 1
    assert stats.diagonal_words == 0


def test_diagonal_word_detected() -> None:
    puzzle = WordSearchPuzzle(
        grid=(("C", "X", "X"), ("X", "A", "X"), ("X", "X", "T")),
        words=(WordPlacement("CAT", 0, 0, 1, 1),),
    )
    stats = analyze_word_search(puzzle)
    assert stats.diagonal_words == 1


def test_longest_and_shortest() -> None:
    blank = ("X", "X", "X", "X")
    puzzle = WordSearchPuzzle(
        grid=(("C", "A", "T", "S"), blank, blank, blank),
        words=(WordPlacement("CATS", 0, 0, 0, 1),),
    )
    stats = analyze_word_search(puzzle)
    assert stats.longest_word == "CATS"
    assert stats.shortest_word == "CATS"


def _stats(**overrides: object) -> WordSearchStats:
    base = dict(
        grid_size=15,
        word_count=0,
        average_word_length=0.0,
        longest_word="",
        shortest_word="",
        overlap_count=0,
        overlap_percentage=0.0,
        hidden_letter_density=0.0,
        diagonal_words=0,
        backward_words=0,
    )
    base.update(overrides)
    return WordSearchStats(**base)  # type: ignore[arg-type]


def test_difficulty_easy_for_tiny_puzzle() -> None:
    assert word_search_difficulty(_stats(word_count=2, average_word_length=3.0)) is Difficulty.EASY


def test_difficulty_scales_up() -> None:
    hard = _stats(
        word_count=16,
        average_word_length=8.0,
        diagonal_words=3,
        backward_words=2,
        hidden_letter_density=70.0,
    )
    assert word_search_difficulty(hard) is Difficulty.EXPERT


def test_generated_puzzle_can_be_analyzed() -> None:
    from assessment_content_engine.generators.word_search import WordSearchConfig, build_word_search

    puzzle = build_word_search(
        ["CAT", "DOG", "BIRD", "FISH", "TIGER", "LION"],
        WordSearchConfig(grid_size=10, word_count=5),
        seed=1,
    )
    stats = analyze_word_search(puzzle)
    assert stats.grid_size == 10
    assert word_search_difficulty(stats) in set(Difficulty)
