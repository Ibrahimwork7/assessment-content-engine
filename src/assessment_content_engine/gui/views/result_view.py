"""Result and statistics view foundation."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from assessment_content_engine.gui.components.buttons import PrimaryButton
from assessment_content_engine.gui.components.cards import PanelCard
from assessment_content_engine.gui.components.layout import ScreenHeader, configure_screen_layout
from assessment_content_engine.gui.scoring import AssessmentResult
from assessment_content_engine.gui.state.session_state import SessionState


class ResultView(QWidget):
    """Completion result screen."""

    def __init__(self, state: SessionState, *, on_home: Callable[[], None]) -> None:
        super().__init__()
        self._state = state
        self._result: AssessmentResult | None = None
        self._summary = QLabel("")
        self._summary.setObjectName("Muted")
        self._summary.setWordWrap(True)

        layout = QVBoxLayout(self)
        configure_screen_layout(layout)
        layout.addWidget(ScreenHeader("Results", "Your latest session summary."))

        panel = PanelCard()
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(28, 26, 28, 26)
        panel_layout.addWidget(self._summary)

        layout.addWidget(panel)
        layout.addStretch(1)

        home = PrimaryButton("Home")
        home.clicked.connect(on_home)
        layout.addWidget(home)

    def set_result(self, result: AssessmentResult) -> None:
        """Set the latest assessment result before navigation."""
        self._result = result

    def refresh(self) -> None:
        if self._result is not None:
            result = self._result
            status = "Completed" if result.completed else result.reason
            self._summary.setText(
                f"{result.game.value.replace('_', ' ').title()} - "
                f"{result.difficulty.value.title()}\n"
                f"{status}\n"
                f"Score: {result.score} / 10\n"
                f"Completion: {result.completion_percent:.0f}%\n"
                f"Time: {result.elapsed_seconds} seconds"
            )
            return
        if self._state.last_error is not None and self._state.current_puzzle is not None:
            self._summary.setText(
                f"{self._state.last_error}\n"
                f"Responses saved after {self._state.elapsed_seconds} seconds."
            )
            return
        if self._state.completed and self._state.current_puzzle is not None:
            self._summary.setText(
                f"Completed in {self._state.elapsed_seconds} seconds."
            )
            return
        self._summary.setText("No completed puzzle in this session yet.")
