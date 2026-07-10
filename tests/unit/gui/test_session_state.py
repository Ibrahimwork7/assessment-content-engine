"""Tests for GUI session state."""

from assessment_content_engine.domain import Difficulty
from assessment_content_engine.gui.state.session_state import SessionState
from assessment_content_engine.puzzle_engine import Game


def test_reset_puzzle_clears_transient_state() -> None:
    state = SessionState(
        selected_game=Game.SUDOKU,
        selected_difficulty=Difficulty.EASY,
        elapsed_seconds=30,
        completed=True,
        last_error="boom",
    )

    state.reset_puzzle()

    assert state.selected_game is Game.SUDOKU
    assert state.selected_difficulty is Difficulty.EASY
    assert state.current_puzzle is None
    assert state.elapsed_seconds == 0
    assert not state.completed
    assert state.last_error is None
