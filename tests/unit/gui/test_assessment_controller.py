"""Tests for reusable assessment policy, monitoring, and persistence."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication, QMessageBox, QWidget

from assessment_content_engine.domain import Difficulty, SudokuPuzzle
from assessment_content_engine.gui.assessment import (
    AssessmentController,
    AssessmentMode,
    AssessmentSnapshot,
    TerminationReason,
    policy_for_mode,
)
from assessment_content_engine.gui.assessment.storage import LocalAssessmentStore
from assessment_content_engine.gui.components.dialogs import confirm_finish
from assessment_content_engine.gui.services.puzzle_service import PuzzleService
from assessment_content_engine.gui.state.session_state import SessionState
from assessment_content_engine.puzzle_engine import Game, PlayerHistoryEntry, Puzzle

GRID = tuple(
    tuple((r * 3 + r // 3 + c) % 9 + 1 if r * 9 + c < 17 else 0 for c in range(9))
    for r in range(9)
)


class _StubService(PuzzleService):
    def __init__(self) -> None:
        self.completed: list[str] = []

    def complete(
        self,
        user_id: str,
        puzzle_id: str,
        *,
        elapsed_seconds: int,
    ) -> PlayerHistoryEntry:
        self.completed.append(puzzle_id)
        return PlayerHistoryEntry(user_id, Game.SUDOKU, puzzle_id, "now", elapsed_seconds)


def _session() -> tuple[SessionState, Puzzle]:
    puzzle = Puzzle("sudoku:test", Game.SUDOKU, Difficulty.EASY, SudokuPuzzle(GRID))
    return (
        SessionState(
            selected_game=Game.SUDOKU,
            selected_difficulty=Difficulty.EASY,
            current_puzzle=puzzle,
        ),
        puzzle,
    )


def _snapshot(state: SessionState, puzzle: Puzzle) -> AssessmentSnapshot:
    return AssessmentSnapshot(
        user_id=state.user_id,
        game=Game.SUDOKU,
        puzzle_id=puzzle.puzzle_id,
        difficulty=Difficulty.EASY,
        elapsed_seconds=12,
        entered_answers={"grid": [[0]]},
        score=100,
        completion_percent=1.0,
        mistakes=1,
    )


def test_mode_policies() -> None:
    practice = policy_for_mode(AssessmentMode.PRACTICE)
    assessment = policy_for_mode(AssessmentMode.ASSESSMENT)

    assert practice.allow_pause and practice.allow_minimize and practice.allow_focus_loss
    assert not assessment.allow_pause
    assert not assessment.allow_minimize
    assert not assessment.allow_focus_loss
    assert assessment.auto_submit


def test_focus_loss_autosaves_logs_and_submits(tmp_path: Path, qapp: QApplication) -> None:
    state, puzzle = _session()
    service = _StubService()
    store_path = tmp_path / "sessions.json"
    controller = AssessmentController(
        state,
        service,
        store=LocalAssessmentStore(store_path),
        show_dialogs=False,
        autosave_interval_ms=60_000,
    )
    terminated: list[TerminationReason] = []
    controller.start_session(
        lambda: _snapshot(state, puzzle),
        lambda reason, _snapshot: terminated.append(reason),
    )
    controller.record_progress()

    window = QWidget()
    controller.install(window)
    assert controller.eventFilter(window, QEvent(QEvent.Type.ApplicationDeactivate))

    assert terminated == [TerminationReason.FOCUS_LOST]
    assert service.completed == [puzzle.puzzle_id]
    records = json.loads(store_path.read_text(encoding="utf-8"))
    assert len(records) == 1
    record = next(iter(records.values()))
    assert record["submitted"] is True
    assert record["snapshot"]["reason"] == "focus_lost"
    assert [event["name"] for event in record["events"]][-2:] == [
        "Assessment Terminated",
        "Auto Submitted",
    ]


def test_practice_mode_allows_focus_loss(tmp_path: Path, qapp: QApplication) -> None:
    state, puzzle = _session()
    controller = AssessmentController(
        state,
        _StubService(),
        mode=AssessmentMode.PRACTICE,
        store=LocalAssessmentStore(tmp_path / "sessions.json"),
        show_dialogs=False,
        autosave_interval_ms=60_000,
    )
    controller.start_session(lambda: _snapshot(state, puzzle), lambda *_args: None)

    assert not controller.terminate(TerminationReason.FOCUS_LOST)
    controller.end_session()


def test_finish_confirmation_does_not_trigger_focus_loss(
    tmp_path: Path,
    qapp: QApplication,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    state, puzzle = _session()
    service = _StubService()
    controller = AssessmentController(
        state,
        service,
        store=LocalAssessmentStore(tmp_path / "sessions.json"),
        show_dialogs=False,
        autosave_interval_ms=60_000,
    )
    terminated: list[TerminationReason] = []
    controller.start_session(
        lambda: _snapshot(state, puzzle),
        lambda reason, _snapshot: terminated.append(reason),
    )
    window = QWidget()
    controller.install(window)

    def question(*_args: object, **_kwargs: object) -> QMessageBox.StandardButton:
        handled = controller.eventFilter(window, QEvent(QEvent.Type.WindowDeactivate))
        assert not handled
        return QMessageBox.StandardButton.No

    monkeypatch.setattr(QMessageBox, "question", question)

    assert not confirm_finish(window)
    assert terminated == []
    assert service.completed == []
    controller.end_session()


def test_finish_confirmation_returns_true_for_yes(
    qapp: QApplication,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        QMessageBox,
        "question",
        lambda *_args, **_kwargs: QMessageBox.StandardButton.Yes,
    )

    assert confirm_finish(QWidget())
