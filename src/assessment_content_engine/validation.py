"""Dataset validation framework.

Validates the record banks (not assembled puzzles) that the engine prepares.
Two levels, both plain functions:

- Row validation: a per-dataset function checks one row's required fields,
  types, length agreement, and allowed values, raising ``DataValidationError``
  for an invalid row.
- Dataset validation: ``validate_csv`` streams the file with ``csv.DictReader``,
  applies the row validator, enforces the dataset-specific duplicate rule with a
  running set (kept single-pass and low-memory), and returns one
  ``ValidationSummary``.
"""

from __future__ import annotations

import csv
from collections.abc import Callable, Mapping
from pathlib import Path

from assessment_content_engine.core import DataValidationError, StorageError
from assessment_content_engine.domain import ValidationSummary
from assessment_content_engine.domain.checks import is_ascii_upper
from assessment_content_engine.registry import RegistryEntry

Row = Mapping[str, str | None]

MAX_ERRORS = 50  # cap the messages kept in a summary; counts stay exact
PARTS_OF_SPEECH = frozenset({"noun", "verb", "adjective", "adverb"})
SUDOKU_CELLS = 81
SUDOKU_MIN_CLUES = 17


def _field(row: Row, name: str) -> str:
    """Return a required, non-empty field, or raise ``DataValidationError``."""
    value = row.get(name)
    if value is None or value == "":
        raise DataValidationError(f"missing field {name!r}")
    return value


def _as_int(value: str, name: str) -> int:
    try:
        return int(value)
    except ValueError:
        raise DataValidationError(f"field {name!r} must be an integer, got {value!r}") from None


# --- Row validators ---


def validate_word_search_row(row: Row) -> None:
    word = _field(row, "word")
    length = _as_int(_field(row, "length"), "length")
    if not (word.isascii() and word.isalpha() and word.islower()):
        raise DataValidationError(f"word {word!r} must be lowercase ascii letters")
    if length != len(word):
        raise DataValidationError(f"length {length} does not match word {word!r}")


def validate_sudoku_row(row: Row) -> None:
    puzzle = _field(row, "puzzle")
    solution = _field(row, "solution")
    clue_count = _as_int(_field(row, "clue_count"), "clue_count")
    if not (len(puzzle) == SUDOKU_CELLS and puzzle.isascii() and puzzle.isdigit()):
        raise DataValidationError(f"puzzle must be {SUDOKU_CELLS} digits")
    if not (
        len(solution) == SUDOKU_CELLS
        and solution.isascii()
        and solution.isdigit()
        and "0" not in solution
    ):
        raise DataValidationError(f"solution must be {SUDOKU_CELLS} digits with no blanks")
    if clue_count != SUDOKU_CELLS - puzzle.count("0"):
        raise DataValidationError(f"clue_count {clue_count} does not match the puzzle")
    if clue_count < SUDOKU_MIN_CLUES:
        raise DataValidationError(f"sudoku must have at least {SUDOKU_MIN_CLUES} clues")


def validate_crossword_answer_row(row: Row) -> None:
    answer = _field(row, "answer")
    score = _as_int(_field(row, "score"), "score")
    length = _as_int(_field(row, "length"), "length")
    if not is_ascii_upper(answer):
        raise DataValidationError(f"answer {answer!r} must be uppercase letters")
    if not 0 <= score <= 100:
        raise DataValidationError(f"score {score} must be between 0 and 100")
    if length != len(answer):
        raise DataValidationError(f"length {length} does not match answer {answer!r}")


def validate_crossword_clue_row(row: Row) -> None:
    answer = _field(row, "answer")
    clue = _field(row, "clue")
    length = _as_int(_field(row, "length"), "length")
    part_of_speech = _field(row, "part_of_speech")
    if not is_ascii_upper(answer):
        raise DataValidationError(f"answer {answer!r} must be uppercase letters")
    if not clue.strip():
        raise DataValidationError("clue text must not be empty")
    if length != len(answer):
        raise DataValidationError(f"length {length} does not match answer {answer!r}")
    if part_of_speech not in PARTS_OF_SPEECH:
        raise DataValidationError(f"part_of_speech {part_of_speech!r} is not allowed")


# --- Dataset-specific duplicate keys ---


def _puzzle_key(row: Row) -> object:
    return _field(row, "puzzle")


def _word_key(row: Row) -> object:
    return _field(row, "word")


def _answer_key(row: Row) -> object:
    return _field(row, "answer")


def _answer_clue_key(row: Row) -> object:
    return _field(row, "answer"), _field(row, "clue")


# Each dataset: its row validator and its duplicate key. Word Search dedupes on
# the word; Crossword Answers on the answer; Crossword Clues only on the whole
# (answer, clue) pair, so an answer may appear in many different clues.
_DATASET_RULES: dict[str, tuple[Callable[[Row], None], Callable[[Row], object]]] = {
    "sudoku": (validate_sudoku_row, _puzzle_key),
    "word_search": (validate_word_search_row, _word_key),
    "crossword_answers": (validate_crossword_answer_row, _answer_key),
    "crossword_clues": (validate_crossword_clue_row, _answer_clue_key),
}


def validate_csv(csv_path: Path, dataset_name: str) -> ValidationSummary:
    """Validate every row of ``csv_path`` under the rules for ``dataset_name``."""
    rules = _DATASET_RULES.get(dataset_name)
    if rules is None:
        raise DataValidationError(f"no validation rules for dataset {dataset_name!r}")
    if not csv_path.is_file():
        raise StorageError(f"dataset csv not found: {csv_path}")
    validate_row, duplicate_key = rules

    total = 0
    invalid = 0
    errors: list[str] = []
    seen: set[object] = set()
    with csv_path.open(newline="", encoding="utf-8") as handle:
        for line_number, row in enumerate(csv.DictReader(handle), start=2):  # header is line 1
            total += 1
            message = _row_error(row, validate_row, duplicate_key, seen)
            if message is not None:
                invalid += 1
                if len(errors) < MAX_ERRORS:
                    errors.append(f"row {line_number}: {message}")
    return ValidationSummary(total, total - invalid, invalid, tuple(errors))


def _row_error(
    row: Row,
    validate_row: Callable[[Row], None],
    duplicate_key: Callable[[Row], object],
    seen: set[object],
) -> str | None:
    """Return an error message for a row, or None if it is valid and unique."""
    try:
        validate_row(row)
    except DataValidationError as exc:
        return str(exc)
    key = duplicate_key(row)
    if key in seen:
        return f"duplicate {key!r}"
    seen.add(key)
    return None


def validate_dataset(entry: RegistryEntry) -> ValidationSummary:
    """Validate a registered dataset by locating and streaming its CSV export."""
    csv_path = entry.version_dir / f"{entry.name}.csv"
    return validate_csv(csv_path, entry.name)
