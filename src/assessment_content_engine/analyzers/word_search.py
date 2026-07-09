"""Word Search puzzle analysis and difficulty.

``analyze_word_search`` measures a generated ``WordSearchPuzzle`` into a
``WordSearchStats`` dataclass; ``word_search_difficulty`` maps those statistics
to a ``Difficulty``. Difficulty is derived from the finished puzzle, not from
any dataset.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from assessment_content_engine.domain import Difficulty, WordSearchPuzzle


@dataclass(frozen=True, slots=True)
class WordSearchStats:
    grid_size: int
    word_count: int
    average_word_length: float
    longest_word: str
    shortest_word: str
    overlap_count: int
    overlap_percentage: float
    hidden_letter_density: float
    diagonal_words: int
    backward_words: int


def _is_backward(d_row: int, d_col: int) -> bool:
    """A placement reads backward if its primary axis runs right-to-left or bottom-to-top."""
    return d_col < 0 or (d_col == 0 and d_row < 0)


def analyze_word_search(puzzle: WordSearchPuzzle) -> WordSearchStats:
    placements = puzzle.words
    grid_size = len(puzzle.grid)
    word_count = len(placements)

    lengths = [len(placement.word) for placement in placements]
    average_length = round(sum(lengths) / word_count, 2) if word_count else 0.0
    longest = max(placements, key=lambda p: len(p.word)).word if placements else ""
    shortest = min(placements, key=lambda p: len(p.word)).word if placements else ""

    covered: Counter[tuple[int, int]] = Counter()
    for placement in placements:
        for index in range(len(placement.word)):
            row = placement.row + placement.d_row * index
            col = placement.col + placement.d_col * index
            covered[(row, col)] += 1

    unique_covered = len(covered)
    overlap_count = sum(1 for count in covered.values() if count >= 2)
    overlap_percentage = round(overlap_count / unique_covered * 100, 2) if unique_covered else 0.0
    density = round(unique_covered / (grid_size * grid_size) * 100, 2) if grid_size else 0.0
    diagonal = sum(1 for p in placements if p.d_row != 0 and p.d_col != 0)
    backward = sum(1 for p in placements if _is_backward(p.d_row, p.d_col))

    return WordSearchStats(
        grid_size=grid_size,
        word_count=word_count,
        average_word_length=average_length,
        longest_word=longest,
        shortest_word=shortest,
        overlap_count=overlap_count,
        overlap_percentage=overlap_percentage,
        hidden_letter_density=density,
        diagonal_words=diagonal,
        backward_words=backward,
    )


def word_search_difficulty(stats: WordSearchStats) -> Difficulty:
    """Score the puzzle's statistics and map the total to a difficulty band."""
    score = 0
    if stats.word_count >= 15:
        score += 2
    elif stats.word_count >= 8:
        score += 1
    if stats.average_word_length >= 7:
        score += 2
    elif stats.average_word_length >= 5:
        score += 1
    if stats.diagonal_words >= 1:
        score += 1
    if stats.backward_words >= 1:
        score += 1
    if stats.hidden_letter_density >= 60:
        score += 1

    if score <= 1:
        return Difficulty.EASY
    if score <= 3:
        return Difficulty.MEDIUM
    if score <= 5:
        return Difficulty.HARD
    return Difficulty.EXPERT
