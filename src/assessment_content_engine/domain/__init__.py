"""Canonical domain models for the Assessment Content Engine.

The single source of truth for the data structures shared across validation,
storage, export, the pipeline, and the API. Models are plain frozen dataclasses
that validate their own structure on construction; they hold no business logic.
"""

from assessment_content_engine.domain.crossword import (
    CrosswordClue,
    CrosswordPuzzle,
    Direction,
)
from assessment_content_engine.domain.difficulty import Difficulty
from assessment_content_engine.domain.metadata import (
    DatasetMetadata,
    DatasetVersion,
    ExportSummary,
    FileChecksum,
    LicenseInfo,
    Manifest,
    SourceInfo,
    ValidationSummary,
)
from assessment_content_engine.domain.sudoku import SudokuPuzzle
from assessment_content_engine.domain.word_search import WordPlacement, WordSearchPuzzle

__all__ = [
    "CrosswordClue",
    "CrosswordPuzzle",
    "DatasetMetadata",
    "DatasetVersion",
    "Difficulty",
    "Direction",
    "ExportSummary",
    "FileChecksum",
    "LicenseInfo",
    "Manifest",
    "SourceInfo",
    "SudokuPuzzle",
    "ValidationSummary",
    "WordPlacement",
    "WordSearchPuzzle",
]
