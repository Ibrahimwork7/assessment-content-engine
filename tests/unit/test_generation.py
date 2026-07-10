"""Tests for the generator layer (Phase 16).

These drive the full pipeline (registry -> validate -> integrity -> build ->
analyze -> difficulty) against the real datasets, so they skip when the
git-ignored processed exports are not present.
"""

import pytest

from assessment_content_engine.analyzers.crossword import CrosswordStats
from assessment_content_engine.analyzers.sudoku import SudokuStats
from assessment_content_engine.analyzers.word_search import WordSearchStats
from assessment_content_engine.domain import (
    CrosswordPuzzle,
    Difficulty,
    SudokuPuzzle,
    WordSearchPuzzle,
)
from assessment_content_engine.generation import (
    generate_crossword,
    generate_sudoku,
    generate_word_search,
)
from assessment_content_engine.generators.crossword import CrosswordConfig
from assessment_content_engine.generators.sudoku import SudokuConfig
from assessment_content_engine.generators.word_search import WordSearchConfig
from assessment_content_engine.registry import build_registry, get_dataset


def _require(dataset: str) -> None:
    entry = get_dataset(build_registry(), dataset)
    if not (entry.version_dir / f"{dataset}.csv").is_file():
        pytest.skip(f"processed export not present: {dataset}")


def test_generate_word_search_result() -> None:
    _require("word_search")
    result = generate_word_search(WordSearchConfig(grid_size=15, word_count=12), seed=1)
    assert isinstance(result.puzzle, WordSearchPuzzle)
    assert isinstance(result.statistics, WordSearchStats)
    assert result.difficulty in set(Difficulty)
    assert result.statistics.grid_size == 15


def test_generate_crossword_result() -> None:
    _require("crossword_answers")
    _require("crossword_clues")
    result = generate_crossword(CrosswordConfig(grid_size=13, word_count=8), seed=1)
    assert isinstance(result.puzzle, CrosswordPuzzle)
    assert isinstance(result.statistics, CrosswordStats)
    assert result.difficulty in set(Difficulty)
    assert result.statistics.word_count == len(result.puzzle.clues)


def test_generate_sudoku_result() -> None:
    _require("sudoku")
    result = generate_sudoku(SudokuConfig(clue_count=30), seed=1)
    assert isinstance(result.puzzle, SudokuPuzzle)
    assert isinstance(result.statistics, SudokuStats)
    assert result.difficulty in set(Difficulty)
    assert result.puzzle.clue_count == 30
    assert result.statistics.clue_count == 30


def test_results_are_deterministic_for_a_seed() -> None:
    _require("word_search")
    first = generate_word_search(WordSearchConfig(grid_size=12, word_count=8), seed=42)
    second = generate_word_search(WordSearchConfig(grid_size=12, word_count=8), seed=42)
    assert first.puzzle.grid == second.puzzle.grid
    assert first.difficulty == second.difficulty
