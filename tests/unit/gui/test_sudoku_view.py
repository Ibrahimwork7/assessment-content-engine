"""Tests for the Sudoku view (gameplay flow through PuzzleService)."""

from __future__ import annotations

import pytest
from PySide6.QtWidgets import QApplication, QPushButton

from assessment_content_engine.domain import Difficulty, SudokuPuzzle
from assessment_content_engine.gui.services.puzzle_service import PuzzleService
from assessment_content_engine.gui.state.session_state import SessionState
from assessment_content_engine.gui.views import sudoku_view as sudoku_view_module
from assessment_content_engine.gui.views.sudoku_view import (
    _BOARD_PAGE,
    _COMPLETED_PAGE,
    SudokuView,
    _format_time,
)
from assessment_content_engine.puzzle_engine import Game, PlayerHistoryEntry, Puzzle

SOLVED = (
    (5, 3, 4, 6, 7, 8, 9, 1, 2),
    (6, 7, 2, 1, 9, 5, 3, 4, 8),
    (1, 9, 8, 3, 4, 2, 5, 6, 7),
    (8, 5, 9, 7, 6, 1, 4, 2, 3),
    (4, 2, 6, 8, 5, 3, 7, 9, 1),
    (7, 1, 3, 9, 2, 4, 8, 5, 6),
    (9, 6, 1, 5, 3, 7, 2, 8, 4),
    (2, 8, 7, 4, 1, 9, 6, 3, 5),
    (3, 4, 5, 2, 8, 6, 1, 7, 9),
)
# The solved grid with one blank at (0, 0); the correct value there is 5.
NEAR_SOLVED = tuple(
    tuple(0 if (r, c) == (0, 0) else SOLVED[r][c] for c in range(9)) for r in range(9)
)


class _StubService(PuzzleService):
    """A PuzzleService that returns a fixed puzzle and records completions."""

    def __init__(self, grid: tuple[tuple[int, ...], ...]) -> None:
        self._puzzle = Puzzle(
            puzzle_id="sudoku:test",
            game=Game.SUDOKU,
            difficulty=Difficulty.EASY,
            content=SudokuPuzzle(grid),
        )
        self.completed_ids: list[str] = []

    def next_puzzle(self, game: Game, difficulty: Difficulty, user_id: str) -> Puzzle:
        return self._puzzle

    def complete(
        self, user_id: str, puzzle_id: str, *, elapsed_seconds: int
    ) -> PlayerHistoryEntry:
        self.completed_ids.append(puzzle_id)
        return PlayerHistoryEntry(user_id, Game.SUDOKU, puzzle_id, "now", elapsed_seconds)


def _state() -> SessionState:
    return SessionState(selected_game=Game.SUDOKU, selected_difficulty=Difficulty.EASY)


def _make_view(
    grid: tuple[tuple[int, ...], ...],
) -> tuple[SudokuView, _StubService, list[str]]:
    service = _StubService(grid)
    events: list[str] = []
    view = SudokuView(
        _state(),
        service,
        on_back=lambda: events.append("back"),
        on_return_to_games=lambda: events.append("games"),
    )
    return view, service, events


def test_format_time() -> None:
    assert _format_time(0) == "00:00"
    assert _format_time(75) == "01:15"


def test_refresh_loads_puzzle_via_service(qapp: QApplication) -> None:
    view, _service, _events = _make_view(NEAR_SOLVED)
    view.refresh()
    assert view._state.current_puzzle is not None
    assert view._state.current_puzzle.puzzle_id == "sudoku:test"
    assert len(view._board._cells) == 81
    assert view._stack.currentIndex() == _BOARD_PAGE


def test_sudoku_controls_include_no_pause_button(qapp: QApplication) -> None:
    view, _service, _events = _make_view(NEAR_SOLVED)
    view.refresh()
    assert not hasattr(view, "_pause_button")


def test_sudoku_controls_remove_hint_master_and_extreme(qapp: QApplication) -> None:
    view, _service, _events = _make_view(NEAR_SOLVED)
    view.refresh()
    board_page = view._stack.widget(_BOARD_PAGE)
    button_labels = {
        button.text() for button in board_page.findChildren(QPushButton)
    }
    assert "Hint" not in button_labels
    assert "Master" not in button_labels
    assert "Extreme" not in button_labels
    assert {"Back", "Home", "Games", "New Game"}.isdisjoint(button_labels)
    assert button_labels == {
        "Undo",
        "Eraser",
        "Notes",
        "Finish Assessment",
        *{str(number) for number in range(1, 10)},
    }


def test_keypad_eraser_and_undo_update_selected_cell(qapp: QApplication) -> None:
    view, _service, _events = _make_view(NEAR_SOLVED)
    view.refresh()
    view._board._select_cell(0, 0)

    view._enter_number(4)
    assert view._board._cells[(0, 0)].value == 4
    view._erase()
    assert view._board._cells[(0, 0)].value == 0
    view._undo()
    assert view._board._cells[(0, 0)].value == 4


def test_wrong_entry_counts_as_one_mistake_not_related_conflicts(qapp: QApplication) -> None:
    view, _service, _events = _make_view(NEAR_SOLVED)
    view.refresh()
    view._board._select_cell(0, 0)

    view._enter_number(6)

    assert view._mistakes == 1
    assert "1/3" in view._mistake_label.text()


def test_three_wrong_entries_end_assessment(qapp: QApplication) -> None:
    view, service, _events = _make_view(NEAR_SOLVED)
    view.refresh()
    view._board._select_cell(0, 0)

    view._enter_number(6)
    view._enter_number(7)
    view._enter_number(8)

    assert view._mistakes == 3
    assert view._completed
    assert not view._state.completed
    assert view._stack.currentIndex() == _COMPLETED_PAGE
    assert "Assessment ended due to mistakes" in view._result_summary.text()
    assert service.completed_ids == ["sudoku:test"]


def test_completion_records_and_shows_result(qapp: QApplication) -> None:
    view, service, _events = _make_view(NEAR_SOLVED)
    view.refresh()
    view._board._cells[(0, 0)].set_value(5)  # complete the puzzle correctly
    assert view._completed
    assert view._state.completed
    assert service.completed_ids == ["sudoku:test"]
    assert view._stack.currentIndex() == _COMPLETED_PAGE
    assert "Score:" in view._result_summary.text()


def test_return_to_games_callback(qapp: QApplication) -> None:
    view, _service, events = _make_view(NEAR_SOLVED)
    view.refresh()
    view._on_return_to_games()
    assert events == ["games"]


def test_finish_can_be_cancelled(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    view, _service, events = _make_view(NEAR_SOLVED)
    view.refresh()
    monkeypatch.setattr(sudoku_view_module, "confirm_finish", lambda _parent: False)

    view._confirm_finish()

    assert not view._completed
    assert events == []
