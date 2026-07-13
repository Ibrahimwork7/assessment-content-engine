"""Tests for the Crossword view (gameplay flow through PuzzleService)."""

from __future__ import annotations

import pytest
from PySide6.QtWidgets import QApplication, QPushButton

from assessment_content_engine.domain import CrosswordClue, CrosswordPuzzle, Difficulty, Direction
from assessment_content_engine.gui.services.puzzle_service import PuzzleService
from assessment_content_engine.gui.state.session_state import SessionState
from assessment_content_engine.gui.views import crossword_view as crossword_view_module
from assessment_content_engine.gui.views.crossword_view import (
    CrosswordView,
    format_clue,
    split_clues,
)
from assessment_content_engine.puzzle_engine import Game, PlayerHistoryEntry, Puzzle

CAT = CrosswordClue(1, Direction.ACROSS, "Feline companion", "CAT", 0, 0)
COW = CrosswordClue(2, Direction.DOWN, "Farm animal", "COW", 0, 0)
PUZZLE_CONTENT = CrosswordPuzzle(3, 3, (CAT, COW))


class _StubService(PuzzleService):
    def __init__(self) -> None:
        self._puzzle = Puzzle(
            puzzle_id="crossword:test",
            game=Game.CROSSWORD,
            difficulty=Difficulty.EASY,
            content=PUZZLE_CONTENT,
        )
        self.completed_ids: list[str] = []

    def next_puzzle(self, game: Game, difficulty: Difficulty, user_id: str) -> Puzzle:
        assert game is Game.CROSSWORD
        assert difficulty is Difficulty.EASY
        assert user_id == "local-player"
        return self._puzzle

    def complete(
        self, user_id: str, puzzle_id: str, *, elapsed_seconds: int
    ) -> PlayerHistoryEntry:
        self.completed_ids.append(puzzle_id)
        return PlayerHistoryEntry(user_id, Game.CROSSWORD, puzzle_id, "now", elapsed_seconds)


def _make_view() -> tuple[CrosswordView, _StubService, list[str]]:
    service = _StubService()
    events: list[str] = []
    state = SessionState(selected_game=Game.CROSSWORD, selected_difficulty=Difficulty.EASY)
    view = CrosswordView(
        state,
        service,
        on_back=lambda: events.append("back"),
        on_complete=lambda _result: events.append("complete"),
    )
    return view, service, events


def _fill(view: CrosswordView) -> None:
    for (row, col), letter in {
        (0, 0): "C",
        (0, 1): "A",
        (0, 2): "T",
        (1, 0): "O",
        (2, 0): "W",
    }.items():
        view._board._cells[(row, col)].setText(letter)
        view._board._handle_value_changed(row, col, letter)


def test_split_clues_and_format_clue() -> None:
    across, down = split_clues((CAT, COW))

    assert across == [CAT]
    assert down == [COW]
    assert format_clue(CAT) == "1. Feline companion (3)"


def test_refresh_loads_crossword_via_service(qapp: QApplication) -> None:
    view, _service, _events = _make_view()

    view.refresh()

    assert view._state.current_puzzle is not None
    assert view._state.current_puzzle.puzzle_id == "crossword:test"
    assert len(view._board._cells) == 9
    assert view._progress.text() == "2 clues"
    assert view._status.text() == "Answers are saved as you type."


def test_clue_click_selects_board_clue(qapp: QApplication) -> None:
    view, _service, _events = _make_view()
    view.refresh()

    view._clue_labels[(2, "down")].clicked.emit(COW)

    assert view._board.active_clue is COW


def test_completion_records_and_navigates_to_result(qapp: QApplication) -> None:
    view, service, events = _make_view()
    view.refresh()

    _fill(view)

    assert not view._completed
    view._finish_early()

    assert view._completed
    assert view._state.completed
    assert service.completed_ids == ["crossword:test"]
    assert events == ["complete"]


def test_answer_feedback_stays_neutral_until_submission(qapp: QApplication) -> None:
    view, _service, _events = _make_view()
    view.refresh()

    view._board._cells[(0, 1)].setText("Z")
    view._board._handle_value_changed(0, 1, "Z")

    assert view._status.text() == "Answers are saved as you type."
    assert view._progress.text() == "2 clues"
    assert not view._board._cells[(0, 1)].property("conflict")
    assert all(
        not label.property("completedClue")
        for label in view._clue_labels.values()
    )


def test_view_has_no_pause_control(qapp: QApplication) -> None:
    view, _service, _events = _make_view()
    view.refresh()
    assert not hasattr(view, "_pause_button")


def test_active_game_only_offers_finish(qapp: QApplication) -> None:
    view, _service, _events = _make_view()
    view.refresh()

    labels = {button.text() for button in view.findChildren(QPushButton)}
    assert labels == {"Finish Assessment"}


def test_finish_can_be_cancelled(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    view, _service, events = _make_view()
    view.refresh()
    monkeypatch.setattr(crossword_view_module, "confirm_finish", lambda _parent: False)

    view._confirm_finish()

    assert not view._completed
    assert events == []


def test_finish_confirmation_yes_submits_assessment(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    view, service, events = _make_view()
    view.refresh()
    monkeypatch.setattr(crossword_view_module, "confirm_finish", lambda _parent: True)

    view._confirm_finish()

    assert view._completed
    assert service.completed_ids == ["crossword:test"]
    assert events == ["complete"]
