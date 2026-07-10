"""Tests for the GUI PuzzleService adapter."""

import pytest

from assessment_content_engine.domain import Difficulty, SudokuPuzzle
from assessment_content_engine.gui.services import puzzle_service
from assessment_content_engine.gui.services.puzzle_service import PuzzleService
from assessment_content_engine.puzzle_engine import (
    Game,
    PlayerHistoryEntry,
    PlayerStatistics,
    Puzzle,
)


def test_next_puzzle_delegates_to_puzzle_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    expected = Puzzle(
        puzzle_id="sudoku:abc",
        game=Game.SUDOKU,
        difficulty=Difficulty.EASY,
        content=SudokuPuzzle(
            (
                (1, 2, 3, 4, 5, 6, 7, 8, 9),
                (4, 5, 6, 7, 8, 9, 1, 2, 3),
                (7, 8, 9, 1, 2, 3, 4, 5, 6),
                (2, 3, 4, 5, 6, 7, 8, 9, 1),
                (5, 6, 7, 8, 9, 1, 2, 3, 4),
                (8, 9, 1, 2, 3, 4, 5, 6, 7),
                (3, 4, 5, 6, 7, 8, 9, 1, 2),
                (6, 7, 8, 9, 1, 2, 3, 4, 5),
                (9, 1, 2, 3, 4, 5, 6, 7, 8),
            )
        ),
    )

    def fake_get_next_puzzle(
        game: Game,
        difficulty: Difficulty,
        user_id: str,
    ) -> Puzzle:
        assert game is Game.SUDOKU
        assert difficulty is Difficulty.EASY
        assert user_id == "player-1"
        return expected

    monkeypatch.setattr(puzzle_service, "get_next_puzzle", fake_get_next_puzzle)

    assert PuzzleService().next_puzzle(
        Game.SUDOKU,
        Difficulty.EASY,
        "player-1",
    ) is expected


def test_complete_delegates_to_puzzle_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    expected = PlayerHistoryEntry(
        user_id="player-1",
        game=Game.SUDOKU,
        puzzle_id="sudoku:abc",
        completed_at="2026-07-10T00:00:00+00:00",
        elapsed_seconds=15,
    )

    def fake_mark_completed(
        user_id: str,
        puzzle_id: str,
        *,
        elapsed_seconds: int | None = None,
    ) -> PlayerHistoryEntry:
        assert user_id == "player-1"
        assert puzzle_id == "sudoku:abc"
        assert elapsed_seconds == 15
        return expected

    monkeypatch.setattr(puzzle_service, "mark_completed", fake_mark_completed)

    assert PuzzleService().complete(
        "player-1",
        "sudoku:abc",
        elapsed_seconds=15,
    ) is expected


def test_statistics_delegates_to_puzzle_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    expected = PlayerStatistics(
        user_id="player-1",
        completed_count=0,
        completed_by_game={Game.SUDOKU: 0, Game.WORD_SEARCH: 0, Game.CROSSWORD: 0},
        last_completed_at=None,
        average_completion_seconds=None,
        best_completion_seconds=None,
        current_streak=0,
    )

    def fake_get_player_statistics(user_id: str) -> PlayerStatistics:
        assert user_id == "player-1"
        return expected

    monkeypatch.setattr(
        puzzle_service,
        "get_player_statistics",
        fake_get_player_statistics,
    )

    assert PuzzleService().statistics("player-1") is expected
