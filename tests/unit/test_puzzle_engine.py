"""Tests for the GUI-facing Puzzle Engine."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import pytest

from assessment_content_engine.core import DataValidationError
from assessment_content_engine.domain import (
    CrosswordClue,
    CrosswordPuzzle,
    Difficulty,
    Direction,
    SudokuPuzzle,
    WordPlacement,
    WordSearchPuzzle,
)
from assessment_content_engine.domain.metadata import DatasetVersion
from assessment_content_engine.puzzle_engine import (
    Game,
    Puzzle,
    get_next_puzzle,
    get_player_statistics,
    has_seen,
    mark_completed,
)

PUZZLE_30 = (
    "530070000"
    "600195000"
    "098000060"
    "800060003"
    "400803001"
    "700020006"
    "060000280"
    "000419005"
    "000080079"
)
PUZZLE_50 = (
    "534678912"
    "672195348"
    "198342567"
    "859761423"
    "426853791"
    "713924856"
    "961537284"
    "287419635"
    "345286179"
)
PUZZLE_50_MASKED = PUZZLE_50[:50] + ("0" * 31)


@dataclass(frozen=True, slots=True)
class FakeEntry:
    name: str
    version_dir: Path
    version: DatasetVersion


class FirstRandom:
    def randrange(self, start: int, stop: int | None = None) -> int:
        return 0


class SequenceRandom:
    def __init__(self, values: list[int]) -> None:
        self.values = values

    def randrange(self, start: int, stop: int | None = None) -> int:
        if stop is None:
            return self.values.pop(0)
        return start + (self.values.pop(0) % (stop - start))


def write_sudoku_csv(tmp_path: Path) -> Path:
    version_dir = tmp_path / "processed" / "sudoku" / "v1.0.0"
    version_dir.mkdir(parents=True)
    csv_path = version_dir / "sudoku.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["puzzle", "solution", "clue_count"])
        writer.writeheader()
        writer.writerow({"puzzle": PUZZLE_30, "solution": PUZZLE_50, "clue_count": "30"})
        writer.writerow({"puzzle": PUZZLE_50_MASKED, "solution": PUZZLE_50, "clue_count": "50"})
    return version_dir


def patch_sudoku_registry(monkeypatch: pytest.MonkeyPatch, version_dir: Path) -> None:
    fake_entry = FakeEntry("sudoku", version_dir, DatasetVersion("1.0.0"))
    monkeypatch.setattr("assessment_content_engine.puzzle_engine.build_registry", lambda: ())
    monkeypatch.setattr(
        "assessment_content_engine.puzzle_engine.get_dataset",
        lambda _registry, _name: fake_entry,
    )


def test_get_next_puzzle_filters_by_difficulty(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    patch_sudoku_registry(monkeypatch, write_sudoku_csv(tmp_path))

    puzzle = get_next_puzzle(
        "sudoku",
        "hard",
        "user-1",
        history_path=tmp_path / "history.json",
        rng=FirstRandom(),  # type: ignore[arg-type]
    )

    assert puzzle.game is Game.SUDOKU
    assert puzzle.difficulty is Difficulty.HARD
    assert isinstance(puzzle.content, SudokuPuzzle)
    assert puzzle.content.clue_count == 30


def test_get_next_puzzle_randomly_selects_eligible_candidate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    patch_sudoku_registry(monkeypatch, write_sudoku_csv(tmp_path))

    puzzle = get_next_puzzle(
        Game.SUDOKU,
        Difficulty.EASY,
        "user-1",
        history_path=tmp_path / "history.json",
        rng=SequenceRandom([0]),  # type: ignore[arg-type]
    )

    assert isinstance(puzzle.content, SudokuPuzzle)
    assert puzzle.content.clue_count == 50


def test_history_excludes_completed_puzzles(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    patch_sudoku_registry(monkeypatch, write_sudoku_csv(tmp_path))
    history_path = tmp_path / "history.json"
    first = get_next_puzzle("sudoku", "hard", "user-1", history_path=history_path)
    mark_completed("user-1", first.puzzle_id, history_path=history_path)

    with pytest.raises(DataValidationError):
        get_next_puzzle("sudoku", "hard", "user-1", history_path=history_path)


def test_mark_completed_prevents_duplicate_history_entries(tmp_path: Path) -> None:
    history_path = tmp_path / "history.json"
    puzzle_id = "sudoku:abc123"

    first = mark_completed("user-1", puzzle_id, history_path=history_path)
    second = mark_completed("user-1", puzzle_id, history_path=history_path)

    assert first == second
    assert first.elapsed_seconds is None
    assert has_seen("user-1", puzzle_id, history_path=history_path)
    assert get_player_statistics("user-1", history_path=history_path).completed_count == 1


def test_get_player_statistics_counts_by_game(tmp_path: Path) -> None:
    history_path = tmp_path / "history.json"
    mark_completed("user-1", "sudoku:abc123", elapsed_seconds=90, history_path=history_path)
    mark_completed(
        "user-1",
        "word_search:def456",
        elapsed_seconds=30,
        history_path=history_path,
    )
    mark_completed("user-2", "crossword:ghi789", history_path=history_path)

    stats = get_player_statistics("user-1", history_path=history_path)

    assert stats.completed_count == 2
    assert stats.completed_by_game[Game.SUDOKU] == 1
    assert stats.completed_by_game[Game.WORD_SEARCH] == 1
    assert stats.completed_by_game[Game.CROSSWORD] == 0
    assert stats.last_completed_at is not None
    assert stats.average_completion_seconds == 60
    assert stats.best_completion_seconds == 30
    assert stats.current_streak == 2


def test_generated_word_search_uses_history_exclusion(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    generated = [
        Puzzle(
            puzzle_id="word_search:first",
            game=Game.WORD_SEARCH,
            difficulty=Difficulty.EASY,
            content=WordSearchPuzzle(
                grid=(("C", "A", "T"), ("X", "X", "X"), ("X", "X", "X")),
                words=(WordPlacement("CAT", 0, 0, 0, 1),),
            ),
        ),
        Puzzle(
            puzzle_id="word_search:second",
            game=Game.WORD_SEARCH,
            difficulty=Difficulty.EASY,
            content=WordSearchPuzzle(
                grid=(("D", "O", "G"), ("X", "X", "X"), ("X", "X", "X")),
                words=(WordPlacement("DOG", 0, 0, 0, 1),),
            ),
        ),
    ]
    monkeypatch.setattr(
        "assessment_content_engine.puzzle_engine._generated_candidates",
        lambda *_args, **_kwargs: generated,
    )
    history_path = tmp_path / "history.json"
    mark_completed("user-1", "word_search:first", history_path=history_path)

    puzzle = get_next_puzzle(
        "word_search",
        "easy",
        "user-1",
        history_path=history_path,
        rng=FirstRandom(),  # type: ignore[arg-type]
    )

    assert puzzle.puzzle_id == "word_search:second"


def test_no_puzzles_remaining_raises_meaningful_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "assessment_content_engine.puzzle_engine._generated_candidates",
        lambda *_args, **_kwargs: [
            Puzzle(
                puzzle_id="crossword:done",
                game=Game.CROSSWORD,
                difficulty=Difficulty.EASY,
                content=CrosswordPuzzle(
                    rows=3,
                    cols=3,
                    clues=(CrosswordClue(1, Direction.ACROSS, "Feline", "CAT", 0, 0),),
                ),
            )
        ],
    )
    history_path = tmp_path / "history.json"
    mark_completed("user-1", "crossword:done", history_path=history_path)

    with pytest.raises(DataValidationError, match="no easy crossword puzzles remain"):
        get_next_puzzle("crossword", "easy", "user-1", history_path=history_path)


def test_default_history_completion_uses_supabase(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorded: list[tuple[object, ...]] = []
    monkeypatch.setattr(
        "assessment_content_engine.puzzle_engine.fetch_player_history",
        lambda _user_id: [],
    )
    monkeypatch.setattr(
        "assessment_content_engine.puzzle_engine.record_player_completion",
        lambda *args: recorded.append(args),
    )

    entry = mark_completed("user-1", "sudoku:remote", elapsed_seconds=42)

    assert entry.puzzle_id == "sudoku:remote"
    assert recorded[0][:3] == ("user-1", "sudoku:remote", "sudoku")
    assert recorded[0][-1] == 42


def test_default_statistics_loads_supabase_history(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "assessment_content_engine.puzzle_engine.fetch_player_history",
        lambda _user_id: [
            {
                "game": "crossword",
                "puzzle_id": "crossword:remote",
                "ended_at": "2026-07-13T10:01:00+00:00",
                "elapsed_seconds": 75,
            }
        ],
    )

    stats = get_player_statistics("user-1")

    assert stats.completed_count == 1
    assert stats.completed_by_game[Game.CROSSWORD] == 1
    assert stats.best_completion_seconds == 75
