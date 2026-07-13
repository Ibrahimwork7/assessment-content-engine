"""Loading screen displayed while a selected puzzle is prepared."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout

from assessment_content_engine.gui.components.background import GradientBackground
from assessment_content_engine.gui.components.cards import PanelCard
from assessment_content_engine.gui.components.layout import configure_screen_layout
from assessment_content_engine.gui.components.loading import LoadingIndicator
from assessment_content_engine.gui.state.session_state import SessionState


class PuzzleLoadingView(GradientBackground):
    """Give immediate visual feedback before synchronous puzzle generation."""

    def __init__(self, state: SessionState) -> None:
        super().__init__()
        self._state = state

        layout = QVBoxLayout(self)
        configure_screen_layout(layout)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        panel = PanelCard()
        panel.setMaximumWidth(520)
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(36, 34, 36, 34)
        panel_layout.setSpacing(18)

        self._title = QLabel("Preparing assessment")
        self._title.setObjectName("ScreenTitle")
        self._title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._subtitle = QLabel("")
        self._subtitle.setObjectName("Muted")
        self._subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        panel_layout.addWidget(self._title)
        panel_layout.addWidget(self._subtitle)
        panel_layout.addSpacing(8)
        panel_layout.addWidget(LoadingIndicator())
        layout.addWidget(panel, alignment=Qt.AlignmentFlag.AlignCenter)

    def refresh(self) -> None:
        game = self._state.selected_game
        difficulty = self._state.selected_difficulty
        game_name = (
            game.value.replace("_", " ").title() if game is not None else "Assessment"
        )
        self._title.setText(f"Preparing {game_name}")
        self._subtitle.setText(
            f"{difficulty.value.title()} puzzle" if difficulty is not None else ""
        )
