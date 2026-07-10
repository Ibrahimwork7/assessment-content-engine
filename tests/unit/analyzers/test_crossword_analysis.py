"""Tests for Crossword puzzle analysis and difficulty."""

from assessment_content_engine.analyzers.crossword import (
    CrosswordStats,
    analyze_crossword,
    crossword_difficulty,
)
from assessment_content_engine.domain import CrosswordClue, CrosswordPuzzle, Difficulty, Direction

# CAT across and COT down crossing at (0, 0) on a 5x5 grid.
CROSSED = CrosswordPuzzle(
    rows=5,
    cols=5,
    clues=(
        CrosswordClue(1, Direction.ACROSS, "A small feline", "CAT", 0, 0),
        CrosswordClue(1, Direction.DOWN, "A bed", "COT", 0, 0),
    ),
)


def test_metrics() -> None:
    stats = analyze_crossword(CROSSED)
    assert stats.word_count == 2
    assert stats.crossing_percentage == 20.0  # 1 crossing of 5 filled cells
    assert stats.average_answer_length == 3.0
    assert stats.average_clue_length == round((len("A small feline") + len("A bed")) / 2, 2)
    assert stats.fill_density == round(5 / 25 * 100, 2)
    assert stats.black_square_percentage == round(20 / 25 * 100, 2)
    assert stats.clue_complexity == 2.5  # "A small feline" (3 words) and "A bed" (2 words)
    assert stats.intersection_score == 0.5  # 1 crossing / 2 words
    assert stats.rare_word_frequency == 0.0  # neither answer reaches length 7


def test_longest_and_shortest_answers() -> None:
    puzzle = CrosswordPuzzle(
        rows=9,
        cols=9,
        clues=(
            CrosswordClue(1, Direction.ACROSS, "clue", "ELEPHANT", 0, 0),
            CrosswordClue(1, Direction.DOWN, "clue", "EEL", 0, 0),
        ),
    )
    stats = analyze_crossword(puzzle)
    assert stats.longest_answer == "ELEPHANT"
    assert stats.shortest_answer == "EEL"
    assert stats.rare_word_frequency == 50.0  # ELEPHANT (8) is rare, EEL (3) is not


def _stats(**overrides: object) -> CrosswordStats:
    base: dict[str, object] = dict(
        word_count=0,
        crossing_percentage=0.0,
        average_answer_length=0.0,
        average_clue_length=0.0,
        black_square_percentage=0.0,
        fill_density=0.0,
        longest_answer="",
        shortest_answer="",
        rare_word_frequency=0.0,
        clue_complexity=0.0,
        intersection_score=0.0,
    )
    base.update(overrides)
    return CrosswordStats(**base)  # type: ignore[arg-type]


def test_difficulty_bands() -> None:
    assert crossword_difficulty(_stats(word_count=2)) is Difficulty.EASY
    expert = _stats(
        word_count=20,
        average_answer_length=7.0,
        crossing_percentage=50.0,
        rare_word_frequency=40.0,
        clue_complexity=7.0,
    )
    assert crossword_difficulty(expert) is Difficulty.EXPERT


def test_generated_crossword_can_be_analyzed() -> None:
    from assessment_content_engine.generators.crossword import CrosswordConfig, build_crossword

    candidates = [("CAT", "feline"), ("CAR", "vehicle"), ("ARC", "curve"), ("TON", "weight")]
    puzzle = build_crossword(candidates, CrosswordConfig(grid_size=9, word_count=4), seed=1)
    stats = analyze_crossword(puzzle)
    assert stats.word_count >= 2
    assert crossword_difficulty(stats) in set(Difficulty)
