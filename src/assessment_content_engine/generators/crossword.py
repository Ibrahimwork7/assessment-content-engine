"""Crossword generator.

Reads the ``crossword_answers`` and ``crossword_clues`` datasets through the
registry, verifies them, joins a clue to each answer, and interlocks answers on
a grid: the first answer is placed across the centre, each subsequent answer is
placed so it crosses an existing letter, and the search backtracks when a branch
cannot be extended. Intersecting letters always match and answers never repeat.
Returns the existing ``CrosswordPuzzle`` domain object.
"""

from __future__ import annotations

import csv
import random
from dataclasses import dataclass

from assessment_content_engine.core import DataValidationError, IntegrityError
from assessment_content_engine.domain import CrosswordClue, CrosswordPuzzle, Direction
from assessment_content_engine.domain.checks import ensure
from assessment_content_engine.integrity import verify_dataset
from assessment_content_engine.registry import RegistryEntry, build_registry, get_dataset
from assessment_content_engine.validation import validate_dataset

ANSWERS_DATASET = "crossword_answers"
CLUES_DATASET = "crossword_clues"
MIN_ANSWER_LENGTH = 3

# A placed answer: its text, clue, start cell, and direction.
Placement = tuple[str, str, int, int, Direction]


@dataclass(frozen=True, slots=True)
class CrosswordConfig:
    grid_size: int = 15
    word_count: int = 10
    pool_size: int = 150
    max_attempts: int = 20000

    def __post_init__(self) -> None:
        ensure(self.grid_size >= 5, "grid_size must be >= 5")
        ensure(self.word_count >= 1, "word_count must be >= 1")
        ensure(self.pool_size >= 1, "pool_size must be >= 1")
        ensure(self.max_attempts >= 1, "max_attempts must be >= 1")


def _cells(answer: str, row: int, col: int, direction: Direction) -> list[tuple[int, int]]:
    if direction is Direction.ACROSS:
        return [(row, col + i) for i in range(len(answer))]
    return [(row + i, col) for i in range(len(answer))]


def _can_place(
    answer: str,
    row: int,
    col: int,
    direction: Direction,
    occupied: dict[tuple[int, int], str],
    grid_size: int,
    *,
    require_intersection: bool,
) -> bool:
    cells = _cells(answer, row, col, direction)
    intersections = 0
    for (r, c), letter in zip(cells, answer, strict=True):
        if not (0 <= r < grid_size and 0 <= c < grid_size):
            return False
        existing = occupied.get((r, c))
        if existing is not None:
            if existing != letter:
                return False
            intersections += 1
    if require_intersection and intersections == 0:
        return False
    # Cap the ends so this answer does not run straight into another word.
    d_row, d_col = (0, 1) if direction is Direction.ACROSS else (1, 0)
    before = (row - d_row, col - d_col)
    after = (cells[-1][0] + d_row, cells[-1][1] + d_col)
    return before not in occupied and after not in occupied


def _find_placements(
    answer: str,
    occupied: dict[tuple[int, int], str],
    grid_size: int,
    rng: random.Random,
    *,
    first: bool,
    limit: int = 20,
) -> list[Placement]:
    if first:
        start = (grid_size - len(answer)) // 2
        centre = grid_size // 2
        return [(answer, "", centre, start, Direction.ACROSS)]

    found: set[tuple[int, int, Direction]] = set()
    for (cell_row, cell_col), letter in occupied.items():
        for index, char in enumerate(answer):
            if char != letter:
                continue
            for direction in (Direction.ACROSS, Direction.DOWN):
                if direction is Direction.ACROSS:
                    row, col = cell_row, cell_col - index
                else:
                    row, col = cell_row - index, cell_col
                if _can_place(
                    answer, row, col, direction, occupied, grid_size, require_intersection=True
                ):
                    found.add((row, col, direction))
    placements = [(answer, "", row, col, direction) for row, col, direction in found]
    rng.shuffle(placements)
    return placements[:limit]


def _number_clues(placements: list[Placement]) -> tuple[CrosswordClue, ...]:
    starts = sorted({(row, col) for _, _, row, col, _ in placements})
    number_of = {cell: index + 1 for index, cell in enumerate(starts)}
    clues = [
        CrosswordClue(number_of[(row, col)], direction, clue, answer, row, col)
        for answer, clue, row, col, direction in placements
    ]
    clues.sort(key=lambda clue: (clue.number, clue.direction.value))
    return tuple(clues)


def build_crossword(
    candidates: list[tuple[str, str]], config: CrosswordConfig, *, seed: int = 0
) -> CrosswordPuzzle:
    """Interlock candidate (answer, clue) pairs into a crossword via backtracking."""
    rng = random.Random(seed)  # noqa: S311  # puzzle layout, not a cryptographic use
    pool = [(a, c) for a, c in candidates if len(a) <= config.grid_size]
    rng.shuffle(pool)
    pool = pool[: config.pool_size]

    occupied: dict[tuple[int, int], str] = {}
    clue_of = dict(pool)
    best: list[Placement] = []
    budget = [config.max_attempts]

    def search(placed: list[Placement], used: set[str]) -> None:
        if len(placed) > len(best):
            best[:] = placed
        if len(best) >= config.word_count or budget[0] <= 0:
            return
        for answer, _clue in pool:
            if answer in used:
                continue
            for _, _, row, col, direction in _find_placements(
                answer, occupied, config.grid_size, rng, first=not placed
            ):
                if budget[0] <= 0:
                    return
                budget[0] -= 1
                cells = _cells(answer, row, col, direction)
                added = [cell for cell in cells if cell not in occupied]
                for cell, letter in zip(cells, answer, strict=True):
                    occupied[cell] = letter
                placement: Placement = (answer, clue_of[answer], row, col, direction)
                placed.append(placement)
                used.add(answer)
                search(placed, used)
                placed.pop()
                used.discard(answer)
                for cell in added:
                    del occupied[cell]
                if len(best) >= config.word_count or budget[0] <= 0:
                    return

    search([], set())
    return CrosswordPuzzle(config.grid_size, config.grid_size, _number_clues(best))


def load_crossword_candidates(
    answers_entry: RegistryEntry, clues_entry: RegistryEntry, max_length: int
) -> list[tuple[str, str]]:
    """Join one clue to each answer that appears in both datasets and fits."""
    clue_of: dict[str, str] = {}
    clues_csv = clues_entry.version_dir / f"{clues_entry.name}.csv"
    with clues_csv.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            answer = row["answer"]
            if answer not in clue_of:  # keep the first clue per answer
                clue_of[answer] = row["clue"]

    candidates: list[tuple[str, str]] = []
    seen: set[str] = set()
    answers_csv = answers_entry.version_dir / f"{answers_entry.name}.csv"
    with answers_csv.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            answer = row["answer"]
            if (
                MIN_ANSWER_LENGTH <= len(answer) <= max_length
                and answer in clue_of
                and answer not in seen
            ):
                seen.add(answer)
                candidates.append((answer, clue_of[answer]))
    return candidates


def _ensure_ready(entry: RegistryEntry, *, tolerate_duplicates: bool = False) -> None:
    summary = validate_dataset(entry)
    if summary.invalid_records:
        duplicates_only = tolerate_duplicates and all("duplicate" in m for m in summary.errors)
        if not duplicates_only:
            raise DataValidationError(
                f"{entry.name} has {summary.invalid_records} invalid records; cannot generate"
            )
    if not verify_dataset(entry).ok:
        raise IntegrityError(f"{entry.name} failed integrity verification; cannot generate")


def generate_crossword(config: CrosswordConfig | None = None, *, seed: int = 0) -> CrosswordPuzzle:
    """Generate a crossword from the verified crossword answer and clue datasets."""
    settings = config if config is not None else CrosswordConfig()
    registry = build_registry()
    answers_entry = get_dataset(registry, ANSWERS_DATASET)
    clues_entry = get_dataset(registry, CLUES_DATASET)

    _ensure_ready(answers_entry)
    # crossword_clues has a few known duplicate (answer, clue) rows; generation
    # keeps one clue per answer, so duplicate-only failures are harmless here.
    _ensure_ready(clues_entry, tolerate_duplicates=True)

    candidates = load_crossword_candidates(answers_entry, clues_entry, settings.grid_size)
    return build_crossword(candidates, settings, seed=seed)
