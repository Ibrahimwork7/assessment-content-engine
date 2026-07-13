"""Tests for the Word Search view (gameplay flow through PuzzleService)."""

from __future__ import annotations

import pytest
from PySide6.QtWidgets import QApplication, QPushButton

from assessment_content_engine.domain import Difficulty, WordSearchPuzzle
from assessment_content_engine.domain.word_search import WordPlacement
from assessment_content_engine.gui.services.puzzle_service import PuzzleService
from assessment_content_engine.gui.state.session_state import SessionState
from assessment_content_engine.gui.views import word_search_view as word_search_view_module
from assessment_content_engine.gui.views.word_search_view import (
    WordSearchView,
    match_placement,
    placement_cells,
)
from assessment_content_engine.puzzle_engine import Game, PlayerHistoryEntry, Puzzle

GRID = (
    ("C", "A", "T"),
    ("O", "X", "X"),
    ("W", "X", "X"),
)
CAT = WordPlacement("CAT", 0, 0, 0, 1)
COW = WordPlacement("COW", 0, 0, 1, 0)
PUZZLE_CONTENT = WordSearchPuzzle(GRID, (CAT, COW))


class _StubService(PuzzleService):
    def __init__(self) -> None:
        self._puzzle = Puzzle(
            puzzle_id="word_search:test",
            game=Game.WORD_SEARCH,
            difficulty=Difficulty.EASY,
            content=PUZZLE_CONTENT,
        )
        self.completed_ids: list[str] = []

    def next_puzzle(self, game: Game, difficulty: Difficulty, user_id: str) -> Puzzle:
        return self._puzzle

    def complete(
        self, user_id: str, puzzle_id: str, *, elapsed_seconds: int
    ) -> PlayerHistoryEntry:
        self.completed_ids.append(puzzle_id)
        return PlayerHistoryEntry(user_id, Game.WORD_SEARCH, puzzle_id, "now", elapsed_seconds)


def _make_view() -> tuple[WordSearchView, _StubService, list[str]]:
    service = _StubService()
    events: list[str] = []
    state = SessionState(selected_game=Game.WORD_SEARCH, selected_difficulty=Difficulty.EASY)
    view = WordSearchView(
        state,
        service,
        on_back=lambda: events.append("back"),
        on_complete=lambda _result: events.append("complete"),
    )
    return view, service, events


# --- Pure matching logic ---


def test_placement_cells() -> None:
    assert placement_cells(CAT) == [(0, 0), (0, 1), (0, 2)]
    assert placement_cells(COW) == [(0, 0), (1, 0), (2, 0)]


def test_match_forward_and_reverse() -> None:
    assert match_placement([(0, 0), (0, 1), (0, 2)], (CAT, COW)) is CAT
    assert match_placement([(0, 2), (0, 1), (0, 0)], (CAT, COW)) is CAT  # reversed


def test_match_none_for_invalid_path() -> None:
    assert match_placement([(1, 1), (2, 2)], (CAT, COW)) is None


# --- View flow (needs QApplication) ---


def test_refresh_loads_puzzle_and_word_list(qapp: QApplication) -> None:
    view, _service, _events = _make_view()
    view.refresh()
    assert view._state.current_puzzle is not None
    assert len(view._grid._cells) == 9
    assert view._found_words == set()
    assert "Found 0 of 2" in view._progress.text()


def test_finding_a_word_updates_state(qapp: QApplication) -> None:
    view, _service, _events = _make_view()
    view.refresh()
    view._handle_selection([(0, 0), (0, 1), (0, 2)])  # CAT
    assert "CAT" in view._found_words
    assert "Found 1 of 2" in view._progress.text()


def test_duplicate_selection_ignored(qapp: QApplication) -> None:
    view, _service, _events = _make_view()
    view.refresh()
    view._handle_selection([(0, 0), (0, 1), (0, 2)])
    view._handle_selection([(0, 2), (0, 1), (0, 0)])  # same word, reversed
    assert view._found_words == {"CAT"}


def test_invalid_selection_finds_nothing(qapp: QApplication) -> None:
    view, _service, _events = _make_view()
    view.refresh()
    view._handle_selection([(1, 1), (2, 2)])  # X diagonal, not a word
    assert view._found_words == set()


def test_completion_records_and_shows_result(qapp: QApplication) -> None:
    view, service, events = _make_view()
    view.refresh()
    view._handle_selection([(0, 0), (0, 1), (0, 2)])  # CAT
    view._handle_selection([(0, 0), (1, 0), (2, 0)])  # COW -> all found
    assert view._completed
    assert view._state.completed
    assert service.completed_ids == ["word_search:test"]
    assert events == ["complete"]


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
    monkeypatch.setattr(word_search_view_module, "confirm_finish", lambda _parent: False)

    view._confirm_finish()

    assert not view._completed
    assert events == []
