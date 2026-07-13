"""Crossword generation algorithm.

Pure puzzle-building and candidate-loading for crosswords. Answers are
interlocked on a grid: the first answer is placed across the centre, each
subsequent answer is placed so it crosses an existing letter, and the search
backtracks when a branch cannot be extended. Intersecting letters always match
and answers never repeat. Registry access, validation, and integrity checks are
orchestrated by the generator layer (``generation``); difficulty is not computed
here. Returns the existing ``CrosswordPuzzle`` domain object.
"""

from __future__ import annotations

import csv
import random
from dataclasses import dataclass

from assessment_content_engine.domain import CrosswordClue, CrosswordPuzzle, Direction
from assessment_content_engine.domain.checks import ensure
from assessment_content_engine.registry import RegistryEntry

MIN_ANSWER_LENGTH = 3

_FAMILIAR_CLUES = {
    "PLAY": "Take part in a game or activity",
    "FALL": "Season between summer and winter",
    "DRAW": "Make a picture with a pencil",
    "GIVE": "Hand something to another person",
    "CALL": "Contact someone by phone",
    "MAKE": "Create or produce something",
    "TURN": "Change direction",
    "BEAT": "A regular rhythm in music",
    "HEAD": "Part of the body above the neck",
    "OPEN": "Not closed",
    "DROP": "Let something fall",
    "LINE": "A long narrow mark",
    "PASS": "Throw a ball to another player",
    "WELL": "A deep hole that provides water",
    "LIFT": "Raise something upward",
    "BLOW": "Move air from the mouth",
    "DEAD": "No longer alive",
    "BASE": "The bottom supporting part",
    "BACK": "The rear part of the body",
    "DOWN": "Toward a lower place",
    "GOOD": "Of high quality",
    "HARD": "Not soft or easy to bend",
    "LEAD": "Guide a person or group",
    "PULL": "Move something toward you",
    "ROLL": "Move by turning over and over",
    "WASH": "Clean with water",
    "WORK": "A job or task",
    "FLAT": "Level and even",
    "HANG": "Suspend from above",
    "HOLD": "Keep in your hand",
    "DEEP": "Extending far below the surface",
    "COLD": "Having a low temperature",
    "SNAP": "Break suddenly with a sharp sound",
    "BREAK": "Separate into pieces or stop working",
    "CLEAR": "Easy to see through or understand",
    "CUT": "Divide with a knife or another sharp tool",
    "CHARGE": "The price asked for something",
    "ACTIVE": "Busy and energetic",
    "DOUBLE": "Twice as much",
    "CENTER": "The middle point",
    "REDUCE": "Make smaller or less",
    "SETTLE": "Resolve a disagreement",
    "SQUARE": "A shape with four equal sides",
    "STRIKE": "Hit with force",
    "STROKE": "A single movement of a pen or brush",
    "ANSWER": "A reply to a question",
    "BROKEN": "Damaged and no longer working",
    "CHANGE": "Make or become different",
    "CORNER": "Where two lines or walls meet",
    "DIRECT": "Guide toward a destination",
    "FREEZE": "Turn from liquid into ice",
    "ATTACK": "Act aggressively against a target",
    "RETURN": "Come or go back",
    "FOLLOW": "Come after or move behind",
    "REPORT": "A written or spoken account",
    "REVIEW": "Examine something again",
}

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


def rank_crossword_candidates(
    candidates: list[tuple[str, str]], config: CrosswordConfig
) -> list[tuple[str, str]]:
    """Rank candidates while keeping difficulty pools varied in answer length."""
    profile_max_length = (
        6
        if config.grid_size <= 9
        else 8
        if config.grid_size <= 11
        else 11
        if config.grid_size <= 13
        else config.grid_size
    )
    eligible = [
        (answer, clue)
        for answer, clue in candidates
        if len(answer) <= profile_max_length
    ]
    letter_frequency: dict[str, int] = {}
    for answer, _clue in eligible:
        for letter in set(answer):
            letter_frequency[letter] = letter_frequency.get(letter, 0) + 1

    def rank(item: tuple[int, tuple[str, str]]) -> tuple[int, ...]:
        source_index, (answer, clue) = item
        distinct_letters = set(answer)
        overlap = sum(letter_frequency.get(letter, 0) - 1 for letter in distinct_letters)
        overlap_density = overlap * 100 // max(len(distinct_letters), 1)
        clue_words = len(clue.split())
        length = len(answer)
        if config.grid_size <= 9:
            familiar = 0 if answer in _FAMILIAR_CLUES else 1
            return (
                familiar,
                abs(length - 4),
                source_index,
                -overlap_density,
                clue_words,
                len(clue),
            )
        if config.grid_size <= 11:
            return (abs(length - 6), source_index, -overlap_density, clue_words)
        if config.grid_size <= 13:
            return (abs(length - 8), source_index, -overlap_density, -clue_words)
        return (-length, source_index, -clue_words, -overlap_density)

    ranked = [candidate for _index, candidate in sorted(enumerate(eligible), key=rank)]
    preferred_lengths: tuple[int, ...]
    if config.grid_size <= 9:
        preferred_lengths = (4, 3, 6, 4, 5, 6)
    elif config.grid_size <= 11:
        preferred_lengths = (6, 5, 7, 6, 4, 8, 5, 3)
    elif config.grid_size <= 13:
        preferred_lengths = (8, 7, 9, 8, 6, 10, 7, 5, 11, 4, 3)
    else:
        preferred_lengths = tuple(range(config.grid_size, MIN_ANSWER_LENGTH - 1, -1))
    return _interleave_answer_lengths(ranked, preferred_lengths)


def _interleave_answer_lengths(
    ranked: list[tuple[str, str]], preferred_lengths: tuple[int, ...]
) -> list[tuple[str, str]]:
    """Round-robin ranked answers by length without changing per-length quality."""
    buckets: dict[int, list[tuple[str, str]]] = {}
    for candidate in ranked:
        buckets.setdefault(len(candidate[0]), []).append(candidate)

    remaining_lengths = tuple(
        length for length in sorted(buckets) if length not in preferred_lengths
    )
    length_order = preferred_lengths + remaining_lengths
    ordered: list[tuple[str, str]] = []
    while any(buckets.values()):
        for length in length_order:
            bucket = buckets.get(length)
            if bucket:
                ordered.append(bucket.pop(0))
    return ordered


def build_crossword(
    candidates: list[tuple[str, str]], config: CrosswordConfig, *, seed: int = 0
) -> CrosswordPuzzle:
    """Interlock candidate (answer, clue) pairs into a crossword via backtracking."""
    rng = random.Random(seed)  # noqa: S311  # puzzle layout, not a cryptographic use
    profile_pool_size = (
        40
        if config.grid_size <= 9
        else 80
        if config.grid_size <= 11
        else 120
        if config.grid_size <= 13
        else 150
    )
    pool = rank_crossword_candidates(candidates, config)[
        : min(config.pool_size, profile_pool_size)
    ]
    rng.shuffle(pool)

    occupied: dict[tuple[int, int], str] = {}
    clue_of = dict(pool)
    best: list[Placement] = []
    budget = [config.max_attempts]
    required_length_variety = min(
        2,
        config.word_count,
        len({len(answer) for answer, _clue in pool}),
    )

    def quality(placements: list[Placement]) -> tuple[int, int]:
        return (len(placements), len({len(answer) for answer, *_rest in placements}))

    def target_reached(placements: list[Placement]) -> bool:
        return (
            len(placements) >= config.word_count
            and quality(placements)[1] >= required_length_variety
        )

    def search(placed: list[Placement], used: set[str]) -> None:
        if quality(placed) > quality(best):
            best[:] = placed
        if (
            target_reached(best)
            or len(placed) >= config.word_count
            or budget[0] <= 0
        ):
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
                if target_reached(best) or budget[0] <= 0:
                    return

    search([], set())
    return CrosswordPuzzle(config.grid_size, config.grid_size, _number_clues(best))


def load_crossword_candidates(
    answers_entry: RegistryEntry, clues_entry: RegistryEntry, max_length: int
) -> list[tuple[str, str]]:
    """Join one clue to each answer that appears in both datasets and fits."""
    clues_of: dict[str, list[str]] = {}
    clues_csv = clues_entry.version_dir / f"{clues_entry.name}.csv"
    with clues_csv.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            answer = row["answer"]
            clues_of.setdefault(answer, []).append(row["clue"])

    ranked_candidates: list[tuple[int, int, str, str]] = []
    seen: set[str] = set()
    answers_csv = answers_entry.version_dir / f"{answers_entry.name}.csv"
    with answers_csv.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            answer = row["answer"]
            if (
                MIN_ANSWER_LENGTH <= len(answer) <= max_length
                and answer in clues_of
                and answer not in seen
            ):
                seen.add(answer)
                clues = clues_of[answer]
                target_words = 6 if max_length <= 9 else 8 if max_length <= 11 else 10
                clue = _FAMILIAR_CLUES.get(answer)
                if clue is None:
                    clue = min(
                        clues,
                        key=lambda value: _clue_readability(value, target_words),
                    )
                ranked_candidates.append(
                    (int(row.get("score", 0)), len(clues), answer, clue)
                )

    if max_length <= 11:
        ranked_candidates.sort(
            key=lambda item: (-item[1], -item[0], len(item[2]), item[2])
        )
    else:
        ranked_candidates.sort(
            key=lambda item: (-item[1], -item[0], -len(item[2]), item[2])
        )
    return [
        (answer, clue)
        for _score, _sense_count, answer, clue in ranked_candidates
    ]


def _clue_readability(clue: str, target_words: int) -> tuple[int, int, int, int]:
    words = [word.strip(".,;:!?()[]'\"") for word in clue.split()]
    long_words = sum(len(word) >= 10 for word in words)
    awkward_markers = sum(marker in clue for marker in ("`", "_", "(", ")"))
    return (long_words, abs(len(words) - target_words), awkward_markers, len(clue))
