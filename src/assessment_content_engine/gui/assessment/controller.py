"""Reusable assessment controller for all GUI games."""

from __future__ import annotations

import logging
from collections.abc import Callable
from uuid import uuid4

from PySide6.QtCore import QEvent, QObject, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox, QWidget

from assessment_content_engine.core import EngineError
from assessment_content_engine.gui.assessment.event_logger import AssessmentEventLogger
from assessment_content_engine.gui.assessment.models import (
    AssessmentEvent,
    AssessmentMode,
    AssessmentSnapshot,
    TerminationReason,
)
from assessment_content_engine.gui.assessment.policy import AssessmentPolicy, policy_for_mode
from assessment_content_engine.gui.assessment.storage import (
    AssessmentStore,
    SupabaseAssessmentStore,
)
from assessment_content_engine.gui.components.dialogs import INTERNAL_DIALOG_PROPERTY
from assessment_content_engine.gui.services.puzzle_service import PuzzleService
from assessment_content_engine.gui.state.session_state import SessionState

LOGGER = logging.getLogger(__name__)


class AssessmentController(QObject):
    """Own policy, monitoring, autosave, logging, and terminal submission."""

    def __init__(
        self,
        state: SessionState,
        service: PuzzleService,
        *,
        mode: AssessmentMode = AssessmentMode.ASSESSMENT,
        store: AssessmentStore | None = None,
        show_dialogs: bool = True,
        autosave_interval_ms: int = 5000,
    ) -> None:
        super().__init__()
        self._state = state
        self._service = service
        self._mode = mode
        self._store = store if store is not None else SupabaseAssessmentStore()
        self._show_dialogs = show_dialogs
        self._logger = AssessmentEventLogger()
        self._window: QWidget | None = None
        self._snapshot_provider: Callable[[], AssessmentSnapshot] | None = None
        self._termination_handler: (
            Callable[[TerminationReason, AssessmentSnapshot], None] | None
        ) = None
        self._session_id: str | None = None
        self._active = False
        self._terminating = False
        self._autosave = QTimer(self)
        self._autosave.setInterval(autosave_interval_ms)
        self._autosave.timeout.connect(self.record_progress)

    @property
    def mode(self) -> AssessmentMode:
        """Return the current execution mode."""
        return self._mode

    @property
    def policy(self) -> AssessmentPolicy:
        """Return the policy for the current execution mode."""
        return policy_for_mode(self._mode)

    @property
    def events(self) -> tuple[AssessmentEvent, ...]:
        """Return the active session's ordered event trail."""
        return self._logger.entries

    def set_mode(self, mode: AssessmentMode) -> None:
        """Change the mode before a session starts."""
        if self._active:
            raise RuntimeError("assessment mode cannot change during an active session")
        self._mode = mode

    def is_secure_mode(self) -> bool:
        """Return whether the active policy enforces assessment security."""
        return self._mode is AssessmentMode.ASSESSMENT

    def install(self, window: QWidget) -> None:
        """Install application and top-level window monitoring."""
        self._window = window
        window.installEventFilter(self)
        application = QApplication.instance()
        if isinstance(application, QApplication):
            application.installEventFilter(self)

    def start_session(
        self,
        snapshot_provider: Callable[[], AssessmentSnapshot],
        termination_handler: Callable[[TerminationReason, AssessmentSnapshot], None],
    ) -> None:
        """Start monitoring and autosaving one loaded puzzle."""
        self.end_session()
        self._snapshot_provider = snapshot_provider
        self._termination_handler = termination_handler
        puzzle = self._state.current_puzzle
        if puzzle is None:
            raise RuntimeError("cannot start an assessment without a current puzzle")
        self._session_id = str(uuid4())
        self._active = True
        self._logger.clear()
        self._logger.record("Assessment Started", {"mode": self._mode.value})
        self._logger.record("Puzzle Loaded", {"puzzle_id": puzzle.puzzle_id})
        self.record_progress("Progress Saved")
        self._autosave.start()

    def end_session(self) -> None:
        """Stop monitoring and persist a normal session ending."""
        if not self._active or self._snapshot_provider is None or self._session_id is None:
            return
        self._autosave.stop()
        try:
            snapshot = self._snapshot_provider()
            self._logger.record("Assessment Completed")
            self._store.submit(self._session_id, self._mode, snapshot, self._logger.entries)
        except Exception:
            LOGGER.exception("Could not persist the completed assessment session")
        finally:
            self._active = False
            self._snapshot_provider = None
            self._termination_handler = None
            self._session_id = None

    def record_progress(self, event_name: str = "Answer Entered") -> None:
        """Autosave the latest game state and append an optional move event."""
        if not self._active or self._snapshot_provider is None or self._session_id is None:
            return
        try:
            snapshot = self._snapshot_provider()
            self._logger.record(event_name)
            self._store.save_progress(self._session_id, self._mode, snapshot, self._logger.entries)
        except Exception:
            LOGGER.exception("Could not autosave assessment progress")

    def terminate(self, reason: TerminationReason) -> bool:
        """Terminate the active secure assessment and submit its latest state."""
        if not self._active or self._terminating or self.policy.allow_focus_loss:
            return False
        if self._snapshot_provider is None or self._session_id is None:
            return False

        self._terminating = True
        self._autosave.stop()
        try:
            snapshot = self._snapshot_provider().with_reason(reason)
            self._state.elapsed_seconds = snapshot.elapsed_seconds
            self._logger.record("Assessment Terminated", {"reason": reason.value})
            if self.policy.auto_submit:
                puzzle = self._state.current_puzzle
                if puzzle is not None:
                    try:
                        self._service.complete(
                            self._state.user_id,
                            puzzle.puzzle_id,
                            elapsed_seconds=snapshot.elapsed_seconds,
                        )
                    except EngineError:
                        LOGGER.exception("Could not auto-submit assessment %s", self._session_id)
                        self._state.last_error = (
                            "Assessment was saved locally but could not be submitted."
                        )
                self._logger.record("Auto Submitted", {"reason": reason.value})
            self._store.submit(self._session_id, self._mode, snapshot, self._logger.entries)
            handler = self._termination_handler
            if self._show_dialogs and self._window is not None:
                QMessageBox.information(
                    self._window,
                    "Assessment Ended",
                    f"Reason: {self._reason_message(reason)}\n\nYour responses have been saved.",
                )
            if handler is not None:
                handler(reason, snapshot)
        except Exception:
            LOGGER.exception("Assessment termination failed for %s", self._session_id)
        finally:
            self._active = False
            self._snapshot_provider = None
            self._termination_handler = None
            self._session_id = None
            self._terminating = False
        return True

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Translate top-level application events into policy violations."""
        if not self._active or not self.is_secure_mode():
            return super().eventFilter(watched, event)

        application = QApplication.instance()
        if isinstance(application, QApplication) and application.property(
            INTERNAL_DIALOG_PROPERTY
        ):
            return super().eventFilter(watched, event)

        event_type = event.type()
        if event_type in (QEvent.Type.ApplicationDeactivate, QEvent.Type.WindowDeactivate):
            self.terminate(TerminationReason.FOCUS_LOST)
            return True
        if event_type is QEvent.Type.FocusOut and watched is self._window:
            self.terminate(TerminationReason.FOCUS_LOST)
            return True
        if event_type is QEvent.Type.WindowStateChange and isinstance(self._window, QWidget):
            if self._window.isMinimized():
                self.terminate(TerminationReason.WINDOW_MINIMIZED)
                self._window.showNormal()
                return True
        if event_type is QEvent.Type.Close and watched is self._window:
            self.terminate(TerminationReason.APPLICATION_CLOSED)
            event.ignore()
            return True
        if event_type is QEvent.Type.KeyPress:
            key = getattr(event, "key", lambda: None)()
            if key == 16777216:  # Qt.Key_Escape without importing the full enum.
                event.accept()
                return True
        return super().eventFilter(watched, event)

    @staticmethod
    def _reason_message(reason: TerminationReason) -> str:
        return {
            TerminationReason.FOCUS_LOST: "Window focus lost.",
            TerminationReason.WINDOW_MINIMIZED: "Window minimized.",
            TerminationReason.APPLICATION_CLOSED: "Application close requested.",
        }[reason]
