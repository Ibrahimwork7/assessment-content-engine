"""Tests for the puzzle loading screen."""

from PySide6.QtWidgets import QApplication

from assessment_content_engine.domain import Difficulty
from assessment_content_engine.gui.state.session_state import SessionState
from assessment_content_engine.gui.views.loading_view import PuzzleLoadingView
from assessment_content_engine.puzzle_engine import Game


def test_loading_view_describes_selected_puzzle(qapp: QApplication) -> None:
    state = SessionState(
        selected_game=Game.CROSSWORD,
        selected_difficulty=Difficulty.MEDIUM,
    )
    view = PuzzleLoadingView(state)

    view.refresh()

    assert view._title.text() == "Preparing Crossword"
    assert view._subtitle.text() == "Medium puzzle"
