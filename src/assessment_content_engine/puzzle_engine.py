"""Lightweight Puzzle Engine for GUI-facing gameplay.

The engine is the narrow public surface a future GUI should call. It hides
dataset files, manifests, registry details, and generation internals behind
plain functions and strongly typed return models.
"""

from __future__ import annotations

import csv
import json
import random
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path

from assessment_content_engine.core import DataValidationError, StorageError, hash_text
from assessment_content_engine.domain import (
    CrosswordPuzzle,
    Difficulty,
    SudokuPuzzle,
    WordSearchPuzzle,
)
from assessment_content_engine.generation import generate_crossword, generate_word_search
from assessment_content_engine.generators.crossword import CrosswordConfig
from assessment_content_engine.generators.word_search import WordSearchConfig
from assessment_content_engine.registry import build_registry, get_dataset
from assessment_content_engine.storage.supabase import (
    fetch_player_history,
    record_player_completion,
)

PUZZLE_ID_SEPARATOR = ":"


class Game(StrEnum):
    SUDOKU = "sudoku"
    WORD_SEARCH = "word_search"
    CROSSWORD = "crossword"


PuzzleContent = SudokuPuzzle | WordSearchPuzzle | CrosswordPuzzle


@dataclass(frozen=True, slots=True)
class Puzzle:
    """A GUI-facing playable puzzle, independent of dataset storage details."""

    puzzle_id: str
    game: Game
    difficulty: Difficulty
    content: PuzzleContent


@dataclass(frozen=True, slots=True)
class PlayerHistoryEntry:
    """One completed puzzle for one user."""

    user_id: str
    game: Game
    puzzle_id: str
    completed_at: str
    elapsed_seconds: int | None = None


@dataclass(frozen=True, slots=True)
class PlayerStatistics:
    """Aggregate local completion statistics for one player."""

    user_id: str
    completed_count: int
    completed_by_game: dict[Game, int]
    last_completed_at: str | None
    average_completion_seconds: int | None
    best_completion_seconds: int | None
    current_streak: int


def _parse_game(game: str | Game) -> Game:
    try:
        return game if isinstance(game, Game) else Game(game)
    except ValueError as exc:
        raise DataValidationError(f"unsupported game: {game}") from exc


def _parse_difficulty(difficulty: str | Difficulty) -> Difficulty:
    try:
        return difficulty if isinstance(difficulty, Difficulty) else Difficulty(difficulty)
    except ValueError as exc:
        raise DataValidationError(f"unsupported difficulty: {difficulty}") from exc


def _load_history(
    history_path: Path | None = None,
    *,
    user_id: str | None = None,
) -> list[PlayerHistoryEntry]:
    if history_path is None:
        if user_id is None:
            return []
        remote_entries: list[PlayerHistoryEntry] = []
        for row in fetch_player_history(user_id):
            game = row.get("game")
            puzzle_id = row.get("puzzle_id")
            completed_at = row.get("ended_at")
            elapsed_seconds = row.get("elapsed_seconds")
            if not (
                isinstance(game, str)
                and isinstance(puzzle_id, str)
                and isinstance(completed_at, str)
            ):
                continue
            remote_entries.append(
                PlayerHistoryEntry(
                    user_id=user_id,
                    game=Game(game),
                    puzzle_id=puzzle_id,
                    completed_at=completed_at,
                    elapsed_seconds=(
                        elapsed_seconds if isinstance(elapsed_seconds, int) else None
                    ),
                )
            )
        return remote_entries
    path = history_path
    if not path.exists():
        return []

    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise StorageError(f"player history must be a JSON list: {path}")

    local_entries: list[PlayerHistoryEntry] = []
    for item in raw:
        if not isinstance(item, dict):
            raise StorageError(f"player history entry must be a JSON object: {path}")
        local_entries.append(
            PlayerHistoryEntry(
                user_id=str(item["user_id"]),
                game=Game(str(item["game"])),
                puzzle_id=str(item["puzzle_id"]),
                completed_at=str(item["completed_at"]),
                elapsed_seconds=(
                    int(item["elapsed_seconds"])
                    if item.get("elapsed_seconds") is not None
                    else None
                ),
            )
        )
    return local_entries


def _write_history(entries: list[PlayerHistoryEntry], history_path: Path | None = None) -> None:
    if history_path is None:
        raise StorageError("local history writes require an explicit test path")
    path = history_path
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [
        {
            "user_id": entry.user_id,
            "game": entry.game.value,
            "puzzle_id": entry.puzzle_id,
            "completed_at": entry.completed_at,
            "elapsed_seconds": entry.elapsed_seconds,
        }
        for entry in entries
    ]
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _seen_ids(user_id: str, game: Game, history_path: Path | None = None) -> set[str]:
    return {
        entry.puzzle_id
        for entry in _load_history(history_path, user_id=user_id)
        if entry.user_id == user_id and entry.game is game
    }


def _puzzle_id(game: Game, *parts: object) -> str:
    digest = hash_text("|".join(str(part) for part in parts))
    return f"{game.value}{PUZZLE_ID_SEPARATOR}{digest}"


def _sudoku_grid(puzzle: str) -> tuple[tuple[int, ...], ...]:
    return tuple(tuple(int(ch) for ch in puzzle[index : index + 9]) for index in range(0, 81, 9))


def _sudoku_clue_range(difficulty: Difficulty) -> range:
    if difficulty is Difficulty.EASY:
        return range(45, 82)
    if difficulty is Difficulty.MEDIUM:
        return range(36, 45)
    if difficulty is Difficulty.HARD:
        return range(27, 36)
    return range(17, 27)


def _word_search_config(difficulty: Difficulty) -> WordSearchConfig:
    if difficulty is Difficulty.EASY:
        return WordSearchConfig(grid_size=10, word_count=6)
    if difficulty is Difficulty.MEDIUM:
        return WordSearchConfig(grid_size=12, word_count=8)
    if difficulty is Difficulty.HARD:
        return WordSearchConfig(grid_size=15, word_count=12)
    return WordSearchConfig(grid_size=18, word_count=16)


def _crossword_config(difficulty: Difficulty) -> CrosswordConfig:
    if difficulty is Difficulty.EASY:
        return CrosswordConfig(grid_size=9, word_count=5)
    if difficulty is Difficulty.MEDIUM:
        return CrosswordConfig(grid_size=11, word_count=7)
    if difficulty is Difficulty.HARD:
        return CrosswordConfig(grid_size=13, word_count=9)
    return CrosswordConfig(grid_size=15, word_count=12)


def _random_seed(rng: random.Random) -> int:
    return rng.randrange(0, 2**32)  # noqa: S311  # gameplay randomness, not security


def _sudoku_candidates(difficulty: Difficulty) -> list[Puzzle]:
    entry = get_dataset(build_registry(), "sudoku")
    csv_path = entry.version_dir / "sudoku.csv"
    if not csv_path.is_file():
        raise StorageError(f"processed sudoku dataset is missing: {csv_path}")

    candidates: list[Puzzle] = []
    clue_range = _sudoku_clue_range(difficulty)
    with csv_path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            clue_count = int(row["clue_count"])
            if clue_count not in clue_range:
                continue
            puzzle_text = row["puzzle"]
            puzzle_id = _puzzle_id(Game.SUDOKU, entry.version.version, puzzle_text)
            candidates.append(
                Puzzle(
                    puzzle_id=puzzle_id,
                    game=Game.SUDOKU,
                    difficulty=difficulty,
                    content=SudokuPuzzle(_sudoku_grid(puzzle_text)),
                )
            )
    return candidates


def _select_sudoku_candidate(
    difficulty: Difficulty,
    seen: set[str],
    rng: random.Random,
) -> Puzzle | None:
    """Select one unseen Sudoku puzzle in a single streaming pass."""
    entry = get_dataset(build_registry(), "sudoku")
    csv_path = entry.version_dir / "sudoku.csv"
    if not csv_path.is_file():
        raise StorageError(f"processed sudoku dataset is missing: {csv_path}")

    clue_range = _sudoku_clue_range(difficulty)
    selected: tuple[str, str] | None = None
    eligible_count = 0
    with csv_path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            clue_count = int(row["clue_count"])
            if clue_count not in clue_range:
                continue
            puzzle_text = row["puzzle"]
            puzzle_id = _puzzle_id(Game.SUDOKU, entry.version.version, puzzle_text)
            if puzzle_id in seen:
                continue
            eligible_count += 1
            if rng.randrange(eligible_count) == 0:  # noqa: S311
                selected = (puzzle_id, puzzle_text)

    if selected is None:
        return None
    puzzle_id, puzzle_text = selected
    return Puzzle(
        puzzle_id=puzzle_id,
        game=Game.SUDOKU,
        difficulty=difficulty,
        content=SudokuPuzzle(_sudoku_grid(puzzle_text)),
    )


def _generated_candidates(
    game: Game,
    difficulty: Difficulty,
    *,
    rng: random.Random,
    attempts: int,
) -> list[Puzzle]:
    candidates: list[Puzzle] = []
    for _ in range(attempts):
        seed = _random_seed(rng)
        if game is Game.WORD_SEARCH:
            word_search_result = generate_word_search(_word_search_config(difficulty), seed=seed)
            puzzle_id = _puzzle_id(
                game,
                difficulty.value,
                word_search_result.puzzle.grid,
                word_search_result.puzzle.words,
            )
            content: PuzzleContent = word_search_result.puzzle
        elif game is Game.CROSSWORD:
            crossword_result = generate_crossword(_crossword_config(difficulty), seed=seed)
            puzzle_id = _puzzle_id(
                game,
                difficulty.value,
                crossword_result.puzzle.rows,
                crossword_result.puzzle.clues,
            )
            content = crossword_result.puzzle
        else:
            raise DataValidationError(f"unsupported generated game: {game.value}")
        candidates.append(Puzzle(puzzle_id, game, difficulty, content))
    return candidates


def get_next_puzzle(
    game: str | Game,
    difficulty: str | Difficulty,
    user_id: str,
    *,
    history_path: Path | None = None,
    rng: random.Random | None = None,
) -> Puzzle:
    """Return a random eligible puzzle the user has not completed."""
    parsed_game = _parse_game(game)
    parsed_difficulty = _parse_difficulty(difficulty)
    active_rng = rng if rng is not None else random.SystemRandom()
    seen = _seen_ids(user_id, parsed_game, history_path)

    if parsed_game is Game.SUDOKU:
        selected = _select_sudoku_candidate(parsed_difficulty, seen, active_rng)
        if selected is None:
            raise DataValidationError(
                f"no {parsed_difficulty.value} {parsed_game.value} puzzles remain "
                f"for user {user_id!r}"
            )
        return selected
    else:
        generated = _generated_candidates(
            parsed_game,
            parsed_difficulty,
            rng=active_rng,
            attempts=3,
        )
        candidates = [puzzle for puzzle in generated if puzzle.puzzle_id not in seen]

    if not candidates:
        raise DataValidationError(
            f"no {parsed_difficulty.value} {parsed_game.value} puzzles remain for user {user_id!r}"
        )
    return candidates[active_rng.randrange(len(candidates))]  # noqa: S311


def _game_from_puzzle_id(puzzle_id: str) -> Game:
    raw_game = puzzle_id.split(PUZZLE_ID_SEPARATOR, maxsplit=1)[0]
    return _parse_game(raw_game)


def has_seen(user_id: str, puzzle_id: str, *, history_path: Path | None = None) -> bool:
    """Return whether a user has completed a puzzle."""
    return any(
        entry.user_id == user_id and entry.puzzle_id == puzzle_id
        for entry in _load_history(history_path, user_id=user_id)
    )


def mark_completed(
    user_id: str,
    puzzle_id: str,
    *,
    elapsed_seconds: int | None = None,
    history_path: Path | None = None,
) -> PlayerHistoryEntry:
    """Record a completed puzzle once and return the history entry."""
    entries = _load_history(history_path, user_id=user_id)
    for entry in entries:
        if entry.user_id == user_id and entry.puzzle_id == puzzle_id:
            return entry

    entry = PlayerHistoryEntry(
        user_id=user_id,
        game=_game_from_puzzle_id(puzzle_id),
        puzzle_id=puzzle_id,
        completed_at=datetime.now(tz=UTC).isoformat(),
        elapsed_seconds=elapsed_seconds,
    )
    if history_path is None:
        record_player_completion(
            user_id,
            puzzle_id,
            entry.game.value,
            entry.completed_at,
            elapsed_seconds,
        )
    else:
        entries.append(entry)
        _write_history(entries, history_path)
    return entry


def get_player_statistics(
    user_id: str,
    *,
    history_path: Path | None = None,
) -> PlayerStatistics:
    """Return local completion statistics for one user."""
    entries = [
        entry
        for entry in _load_history(history_path, user_id=user_id)
        if entry.user_id == user_id
    ]
    completed_by_game = {game: 0 for game in Game}
    for entry in entries:
        completed_by_game[entry.game] += 1
    last_completed_at = max((entry.completed_at for entry in entries), default=None)
    completed_times = [
        entry.elapsed_seconds for entry in entries if entry.elapsed_seconds is not None
    ]
    return PlayerStatistics(
        user_id=user_id,
        completed_count=len(entries),
        completed_by_game=completed_by_game,
        last_completed_at=last_completed_at,
        average_completion_seconds=(
            sum(completed_times) // len(completed_times) if completed_times else None
        ),
        best_completion_seconds=min(completed_times) if completed_times else None,
        current_streak=len(entries),
    )


__all__ = [
    "Game",
    "PlayerHistoryEntry",
    "PlayerStatistics",
    "Puzzle",
    "get_next_puzzle",
    "get_player_statistics",
    "has_seen",
    "mark_completed",
]
