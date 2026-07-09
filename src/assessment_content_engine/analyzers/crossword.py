from __future__ import annotations

from dataclasses import dataclass

from assessment_content_engine.domain.crossword import (
    CrosswordPuzzle,
    Direction,
)


@dataclass(frozen=True, slots=True)
class CrosswordAnalysis:
    total_words: int
    across_words: int
    down_words: int
    average_word_length: float
    longest_word_length: int
    shortest_word_length: int
    intersections: int
    filled_cells: int
    blank_cells: int
    grid_utilization: float
    unused_rows: int
    unused_columns: int


def analyze_crossword(puzzle: CrosswordPuzzle) -> CrosswordAnalysis:
    total_words = len(puzzle.clues)

    across_words = sum(
        clue.direction is Direction.ACROSS
        for clue in puzzle.clues
    )

    down_words = sum(
        clue.direction is Direction.DOWN
        for clue in puzzle.clues
    )

    lengths = [clue.length for clue in puzzle.clues]

    average_word_length = sum(lengths) / total_words
    longest_word_length = max(lengths)
    shortest_word_length = min(lengths)

    occupied: dict[tuple[int, int], int] = {}

    for clue in puzzle.clues:
        for cell in clue.cells():
            occupied[cell] = occupied.get(cell, 0) + 1

    intersections = sum(
        count > 1
        for count in occupied.values()
    )

    filled_cells = len(occupied)

    total_cells = puzzle.rows * puzzle.cols

    blank_cells = total_cells - filled_cells

    grid_utilization = (
        filled_cells / total_cells
    ) * 100

    used_rows = {
        row
        for row, _ in occupied
    }

    used_columns = {
        col
        for _, col in occupied
    }

    unused_rows = puzzle.rows - len(used_rows)
    unused_columns = puzzle.cols - len(used_columns)

    return CrosswordAnalysis(
        total_words=total_words,
        across_words=across_words,
        down_words=down_words,
        average_word_length=average_word_length,
        longest_word_length=longest_word_length,
        shortest_word_length=shortest_word_length,
        intersections=intersections,
        filled_cells=filled_cells,
        blank_cells=blank_cells,
        grid_utilization=grid_utilization,
        unused_rows=unused_rows,
        unused_columns=unused_columns,
    )