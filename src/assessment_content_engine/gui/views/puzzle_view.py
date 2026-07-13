"""Puzzle loading view foundation."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from assessment_content_engine.core import EngineError
from assessment_content_engine.gui.components.buttons import GhostButton, PrimaryButton
from assessment_content_engine.gui.components.cards import PanelCard
from assessment_content_engine.gui.components.dialogs import show_error
from assessment_content_engine.gui.components.layout import ScreenHeader, configure_screen_layout
from assessment_content_engine.gui.components.timer import GameTimer
from assessment_content_engine.gui.services.puzzle_service import PuzzleService
from assessment_content_engine.gui.state.session_state import SessionState


class PuzzleView(QWidget):
    """Foundation view that loads puzzles through the GUI service."""

    def __init__(
        self,
        state: SessionState,
        service: PuzzleService,
        *,
        on_back: Callable[[], None],
        on_complete: Callable[[], None],
    ) -> None:
        super().__init__()
        self._state = state
        self._service = service
        self._on_complete = on_complete
        self._timer = GameTimer()

        layout = QVBoxLayout(self)
        configure_screen_layout(layout)

        self._header = ScreenHeader("Puzzle", "Preparing your next challenge.")
        self._status = QLabel("")
        self._status.setObjectName("Muted")
        self._status.setWordWrap(True)

        submit = PrimaryButton("Submit")
        submit.clicked.connect(self._submit)
        back = GhostButton("Back")
        back.clicked.connect(on_back)

        panel = PanelCard()
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(28, 26, 28, 26)
        panel_layout.setSpacing(16)
        panel_layout.addWidget(self._timer)
        panel_layout.addWidget(self._status)

        layout.addWidget(self._header)
        layout.addWidget(panel)
        layout.addStretch(1)
        layout.addWidget(submit)
        layout.addWidget(back)

    def refresh(self) -> None:
        if self._state.selected_game is None or self._state.selected_difficulty is None:
            self._status.setText("Select a game and difficulty first.")
            return
        self._header.set_title(self._state.selected_game.value.replace("_", " ").title())
        self._status.setText("Loading puzzle...")
        if self._state.current_puzzle is None:
            try:
                self._state.current_puzzle = self._service.next_puzzle(
                    self._state.selected_game,
                    self._state.selected_difficulty,
                    self._state.user_id,
                )
            except EngineError as exc:
                self._state.last_error = str(exc)
                self._status.setText("Puzzle could not be loaded.")
                show_error(self, "Puzzle Error", str(exc))
                return
        self._state.last_error = None
        self._status.setText("Puzzle loaded. Game board arrives in the next GUI phase.")
        self._timer.start()

    def _submit(self) -> None:
        if self._state.current_puzzle is None:
            return
        self._timer.stop()
        self._state.elapsed_seconds = self._timer.elapsed_seconds
        self._state.completed = True
        self._service.complete(
            self._state.user_id,
            self._state.current_puzzle.puzzle_id,
            elapsed_seconds=self._state.elapsed_seconds,
        )
        self._on_complete()
