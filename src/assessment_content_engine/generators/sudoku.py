from __future__ import annotations

from assessment_content_engine.domain.sudoku import Difficulty, SudokuPuzzle


def generate_sudoku(
    puzzle: str,
    solution: str,
    difficulty: Difficulty = Difficulty.MEDIUM,
) -> SudokuPuzzle:
    """Create a validated SudokuPuzzle from dataset strings."""

    del solution

    grid = tuple(
        tuple(int(ch) for ch in puzzle[i : i + 9])
        for i in range(0, 81, 9)
    )

    return SudokuPuzzle(
        grid=grid,
        difficulty=difficulty,
    )