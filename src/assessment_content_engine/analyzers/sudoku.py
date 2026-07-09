from __future__ import annotations

from collections import Counter
from statistics import mean

from assessment_content_engine.domain.sudoku import SudokuPuzzle


def analyze_sudoku(puzzle: SudokuPuzzle) -> dict[str, object]:
    clues = puzzle.clue_count

    digits = Counter(
        cell
        for row in puzzle.grid
        for cell in row
        if cell != 0
    )

    return {
        "difficulty": puzzle.difficulty.value,
        "clues": clues,
        "filled_cells": clues,
        "blank_cells": 81 - clues,
        "mean_digit": round(mean(digits.elements()), 2),
        "digit_distribution": dict(sorted(digits.items())),
    }