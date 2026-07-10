"""Generator layer — the unified entry points for producing puzzles.

Each function wires the full pipeline for one assessment type: consult the
registry, verify the dataset (validation + integrity), build the puzzle, analyze
it, and attach the computed difficulty. The result bundles the puzzle, its
statistics, and its difficulty. Plain functions only — no service classes,
factories, or wrappers.
"""

from __future__ import annotations

from dataclasses import dataclass

from assessment_content_engine.analyzers.crossword import (
    CrosswordStats,
    analyze_crossword,
    crossword_difficulty,
)
from assessment_content_engine.analyzers.sudoku import (
    SudokuStats,
    analyze_sudoku,
    sudoku_difficulty,
)
from assessment_content_engine.analyzers.word_search import (
    WordSearchStats,
    analyze_word_search,
    word_search_difficulty,
)
from assessment_content_engine.core import DataValidationError, IntegrityError
from assessment_content_engine.domain import (
    CrosswordPuzzle,
    Difficulty,
    SudokuPuzzle,
    WordSearchPuzzle,
)
from assessment_content_engine.generators.crossword import (
    CrosswordConfig,
    build_crossword,
    load_crossword_candidates,
)
from assessment_content_engine.generators.sudoku import (
    SudokuConfig,
    build_sudoku,
    load_sudoku_candidates,
)
from assessment_content_engine.generators.word_search import (
    WordSearchConfig,
    build_word_search,
    load_candidate_words,
)
from assessment_content_engine.integrity import verify_dataset
from assessment_content_engine.registry import RegistryEntry, build_registry, get_dataset
from assessment_content_engine.validation import validate_dataset


@dataclass(frozen=True, slots=True)
class WordSearchResult:
    puzzle: WordSearchPuzzle
    statistics: WordSearchStats
    difficulty: Difficulty


@dataclass(frozen=True, slots=True)
class CrosswordResult:
    puzzle: CrosswordPuzzle
    statistics: CrosswordStats
    difficulty: Difficulty


@dataclass(frozen=True, slots=True)
class SudokuResult:
    puzzle: SudokuPuzzle
    statistics: SudokuStats
    difficulty: Difficulty


def _ensure_ready(entry: RegistryEntry, *, tolerate_duplicates: bool = False) -> None:
    """Verify a dataset is valid and intact before it is used for generation."""
    summary = validate_dataset(entry)
    if summary.invalid_records:
        duplicates_only = tolerate_duplicates and all("duplicate" in m for m in summary.errors)
        if not duplicates_only:
            raise DataValidationError(
                f"{entry.name} has {summary.invalid_records} invalid records; cannot generate"
            )
    if not verify_dataset(entry).ok:
        raise IntegrityError(f"{entry.name} failed integrity verification; cannot generate")


def generate_word_search(
    config: WordSearchConfig | None = None, *, seed: int = 0
) -> WordSearchResult:
    settings = config if config is not None else WordSearchConfig()
    entry = get_dataset(build_registry(), "word_search")
    _ensure_ready(entry)
    words = load_candidate_words(entry, settings.grid_size)
    puzzle = build_word_search(words, settings, seed=seed)
    statistics = analyze_word_search(puzzle)
    return WordSearchResult(puzzle, statistics, word_search_difficulty(statistics))


def generate_crossword(config: CrosswordConfig | None = None, *, seed: int = 0) -> CrosswordResult:
    settings = config if config is not None else CrosswordConfig()
    registry = build_registry()
    answers_entry = get_dataset(registry, "crossword_answers")
    clues_entry = get_dataset(registry, "crossword_clues")
    _ensure_ready(answers_entry)
    # crossword_clues has a few known duplicate (answer, clue) rows; generation
    # keeps one clue per answer, so duplicate-only failures are harmless here.
    _ensure_ready(clues_entry, tolerate_duplicates=True)
    candidates = load_crossword_candidates(answers_entry, clues_entry, settings.grid_size)
    puzzle = build_crossword(candidates, settings, seed=seed)
    statistics = analyze_crossword(puzzle)
    return CrosswordResult(puzzle, statistics, crossword_difficulty(statistics))


def generate_sudoku(config: SudokuConfig | None = None, *, seed: int = 0) -> SudokuResult:
    settings = config if config is not None else SudokuConfig()
    entry = get_dataset(build_registry(), "sudoku")
    _ensure_ready(entry)
    puzzles = load_sudoku_candidates(entry, settings.clue_count, settings.pool_size)
    if not puzzles:
        raise DataValidationError(
            f"no sudoku puzzles with {settings.clue_count} clues were found"
        )
    puzzle = build_sudoku(puzzles, settings, seed=seed)
    statistics = analyze_sudoku(puzzle)
    return SudokuResult(puzzle, statistics, sudoku_difficulty(statistics))
