"""Puzzle difficulty levels.

Difficulty is a property of a generated puzzle, computed by the puzzle
analyzers after the puzzle is built. It is never a property of a dataset, and
puzzles do not carry it as a construction field — the generator layer attaches
the computed difficulty to the finished result.
"""

from __future__ import annotations

from enum import StrEnum


class Difficulty(StrEnum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"
    EXPERT = "expert"
