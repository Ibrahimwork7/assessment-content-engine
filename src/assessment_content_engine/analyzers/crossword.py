"""Crossword puzzle analysis and difficulty.

``analyze_crossword`` measures a generated ``CrosswordPuzzle`` into a
``CrosswordStats`` dataclass; ``crossword_difficulty`` maps those statistics to
a ``Difficulty``. Difficulty is derived from the finished puzzle, never from a
dataset.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from statistics import mean

from assessment_content_engine.domain import CrosswordPuzzle, Difficulty

RARE_ANSWER_LENGTH = 7  # answers this long or longer are treated as rarer fill


@dataclass(frozen=True, slots=True)
class CrosswordStats:
    word_count: int
    crossing_percentage: float
    average_answer_length: float
    average_clue_length: float
    black_square_percentage: float
    fill_density: float
    longest_answer: str
    shortest_answer: str
    rare_word_frequency: float
    clue_complexity: float
    intersection_score: float


def analyze_crossword(puzzle: CrosswordPuzzle) -> CrosswordStats:
    clues = puzzle.clues
    word_count = len(clues)
    total_cells = puzzle.rows * puzzle.cols

    covered: Counter[tuple[int, int]] = Counter()
    for clue in clues:
        for cell in clue.cells():
            covered[cell] += 1
    filled = len(covered)
    crossings = sum(1 for count in covered.values() if count >= 2)

    answer_lengths = [clue.length for clue in clues]
    clue_lengths = [len(clue.text) for clue in clues]
    rare = sum(1 for clue in clues if clue.length >= RARE_ANSWER_LENGTH)

    return CrosswordStats(
        word_count=word_count,
        crossing_percentage=round(crossings / filled * 100, 2) if filled else 0.0,
        average_answer_length=round(mean(answer_lengths), 2),
        average_clue_length=round(mean(clue_lengths), 2),
        black_square_percentage=round((total_cells - filled) / total_cells * 100, 2),
        fill_density=round(filled / total_cells * 100, 2),
        longest_answer=max(clues, key=lambda clue: clue.length).answer,
        shortest_answer=min(clues, key=lambda clue: clue.length).answer,
        rare_word_frequency=round(rare / word_count * 100, 2),
        clue_complexity=round(mean(len(clue.text.split()) for clue in clues), 2),
        intersection_score=round(crossings / word_count, 2),
    )


def crossword_difficulty(stats: CrosswordStats) -> Difficulty:
    """Score the puzzle's statistics and map the total to a difficulty band."""
    score = 0
    if stats.word_count >= 15:
        score += 2
    elif stats.word_count >= 8:
        score += 1
    if stats.average_answer_length >= 6:
        score += 2
    elif stats.average_answer_length >= 5:
        score += 1
    if stats.crossing_percentage >= 40:
        score += 2
    elif stats.crossing_percentage >= 25:
        score += 1
    if stats.rare_word_frequency >= 30:
        score += 1
    if stats.clue_complexity >= 6:
        score += 1

    if score <= 1:
        return Difficulty.EASY
    if score <= 3:
        return Difficulty.MEDIUM
    if score <= 5:
        return Difficulty.HARD
    return Difficulty.EXPERT
