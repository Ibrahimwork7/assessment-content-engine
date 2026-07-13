"""Tests for nonblocking puzzle loading in the application shell."""

from __future__ import annotations

import threading
import time
from pathlib import Path

from PySide6.QtWidgets import QApplication, QProgressBar

from assessment_content_engine.domain import Difficulty, SudokuPuzzle
from assessment_content_engine.gui.app import MainWindow
from assessment_content_engine.gui.assessment import AssessmentMode
from assessment_content_engine.gui.assessment.storage import LocalAssessmentStore
from assessment_content_engine.gui.services.puzzle_service import PuzzleService
from assessment_content_engine.gui.state.session_state import SessionState
from assessment_content_engine.puzzle_engine import Game, Puzzle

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


class _DelayedService(PuzzleService):
    def __init__(self) -> None:
        self.worker_thread_id: int | None = None

    def next_puzzle(self, game: Game, difficulty: Difficulty, user_id: str) -> Puzzle:
        self.worker_thread_id = threading.get_ident()
        time.sleep(0.2)
        return Puzzle(
            puzzle_id="sudoku:delayed",
            game=game,
            difficulty=difficulty,
            content=SudokuPuzzle(SOLVED),
        )


def _process_events(qapp: QApplication, seconds: float) -> None:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        qapp.processEvents()
        time.sleep(0.01)


def test_loading_screen_remains_responsive_until_puzzle_arrives(
    qapp: QApplication,
    tmp_path: Path,
) -> None:
    service = _DelayedService()
    state = SessionState(
        selected_game=Game.SUDOKU,
        selected_difficulty=Difficulty.EASY,
    )
    window = MainWindow(
        state=state,
        puzzle_service=service,
        assessment_mode=AssessmentMode.PRACTICE,
        assessment_store=LocalAssessmentStore(tmp_path / "sessions.json"),
    )
    main_thread_id = threading.get_ident()

    window.show_puzzle()

    assert window._stack.currentWidget() is window._loading
    indicator = window._loading.findChild(QProgressBar)
    assert indicator is not None
    assert (indicator.minimum(), indicator.maximum()) == (0, 0)
    _process_events(qapp, 0.04)
    assert window._stack.currentWidget() is window._loading

    for _ in range(200):
        if window._stack.currentWidget() is window._sudoku:
            break
        qapp.processEvents()
        time.sleep(0.01)

    assert window._stack.currentWidget() is window._sudoku
    assert state.current_puzzle is not None
    assert state.current_puzzle.puzzle_id == "sudoku:delayed"
    assert service.worker_thread_id != main_thread_id
    _process_events(qapp, 0.02)
    window.close()
