"""Word Search generation algorithm.

Pure puzzle-building and candidate-loading for word search. The dataset is read
here (candidate words) but registry access, validation, and integrity checks are
orchestrated by the generator layer (``generation``), which also attaches
difficulty. Difficulty is not computed here.
"""

from __future__ import annotations

import csv
import random
from dataclasses import dataclass

from assessment_content_engine.domain import WordPlacement, WordSearchPuzzle
from assessment_content_engine.domain.checks import ensure
from assessment_content_engine.registry import RegistryEntry

MIN_WORD_LENGTH = 3
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
# All eight directions: horizontal, vertical, and both diagonals, forwards/back.
DIRECTIONS = tuple((dr, dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if (dr, dc) != (0, 0))


@dataclass(frozen=True, slots=True)
class WordSearchConfig:
    grid_size: int = 15
    word_count: int = 10
    placement_attempts: int = 200

    def __post_init__(self) -> None:
        ensure(self.grid_size >= MIN_WORD_LENGTH, f"grid_size must be >= {MIN_WORD_LENGTH}")
        ensure(self.word_count >= 1, "word_count must be >= 1")
        ensure(self.placement_attempts >= 1, "placement_attempts must be >= 1")


def load_candidate_words(entry: RegistryEntry, max_length: int) -> list[str]:
    """Return the dataset's words, uppercased, de-duplicated, and length-filtered."""
    csv_path = entry.version_dir / f"{entry.name}.csv"
    seen: set[str] = set()
    words: list[str] = []
    with csv_path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            word = row["word"].upper()
            if MIN_WORD_LENGTH <= len(word) <= max_length and word not in seen:
                seen.add(word)
                words.append(word)
    return words


def _try_place(
    grid: list[list[str | None]], word: str, rng: random.Random, attempts: int
) -> WordPlacement | None:
    size = len(grid)
    last = len(word) - 1
    for _ in range(attempts):
        d_row, d_col = rng.choice(DIRECTIONS)
        row = rng.randrange(size)
        col = rng.randrange(size)
        end_row = row + d_row * last
        end_col = col + d_col * last
        if not (0 <= end_row < size and 0 <= end_col < size):
            continue
        cells = [(row + d_row * i, col + d_col * i) for i in range(len(word))]
        if any(grid[r][c] is not None and grid[r][c] != word[i] for i, (r, c) in enumerate(cells)):
            continue  # collision with a different letter; retry
        for (r, c), letter in zip(cells, word, strict=True):
            grid[r][c] = letter
        return WordPlacement(word, row, col, d_row, d_col)
    return None


def build_word_search(
    words: list[str], config: WordSearchConfig, *, seed: int = 0
) -> WordSearchPuzzle:
    """Place candidate words into a grid and fill the rest with random letters."""
    rng = random.Random(seed)  # noqa: S311  # puzzle layout, not a cryptographic use
    size = config.grid_size
    grid: list[list[str | None]] = [[None] * size for _ in range(size)]

    pool = [word for word in words if len(word) <= size]
    rng.shuffle(pool)

    placements: list[WordPlacement] = []
    placed: set[str] = set()
    for word in pool:
        if len(placements) >= config.word_count:
            break
        if word in placed:
            continue
        placement = _try_place(grid, word, rng, config.placement_attempts)
        if placement is not None:
            placements.append(placement)
            placed.add(word)

    filled = tuple(
        tuple(cell if cell is not None else rng.choice(ALPHABET) for cell in row) for row in grid
    )
    return WordSearchPuzzle(filled, tuple(placements))
