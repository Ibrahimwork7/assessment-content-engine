"""Home screen for the desktop GUI."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QLineEdit, QVBoxLayout

from assessment_content_engine.gui.components.background import GradientBackground
from assessment_content_engine.gui.components.buttons import GhostButton, PrimaryButton
from assessment_content_engine.gui.components.cards import GlassCard
from assessment_content_engine.gui.components.layout import configure_screen_layout
from assessment_content_engine.gui.state.session_state import SessionState


class HomeView(GradientBackground):
    """Professional application entry screen."""

    def __init__(
        self,
        state: SessionState,
        *,
        on_start: Callable[[], None],
        on_statistics: Callable[[], None],
    ) -> None:
        super().__init__()
        self._state = state
        self._on_start = on_start
        self._on_statistics = on_statistics

        layout = QVBoxLayout(self)
        configure_screen_layout(layout)
        layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        kicker = QLabel("Local Puzzle Studio")
        kicker.setObjectName("HeroKicker")
        title = QLabel("Assessment Content Engine")
        title.setObjectName("HeroTitle")
        title.setMinimumWidth(840)
        subtitle = QLabel("A polished desktop home for puzzle assessment and play.")
        subtitle.setObjectName("Muted")
        subtitle.setWordWrap(True)

        self._user_id = QLineEdit(state.user_id)
        self._user_id.setPlaceholderText("Player name")

        start = PrimaryButton("Start")
        start.clicked.connect(self._start)
        statistics = GhostButton("Statistics")
        statistics.clicked.connect(self._statistics)

        panel = GlassCard()
        panel.setMinimumWidth(920)
        panel.setMaximumWidth(960)
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(44, 42, 44, 42)
        panel_layout.setSpacing(20)
        panel_layout.addWidget(kicker)
        panel_layout.addWidget(title)
        panel_layout.addWidget(subtitle)
        panel_layout.addSpacing(16)
        panel_layout.addWidget(self._user_id)
        panel_layout.addSpacing(10)
        panel_layout.addWidget(start)
        panel_layout.addWidget(statistics)

        layout.addWidget(panel, alignment=Qt.AlignmentFlag.AlignHCenter)
        layout.addStretch(1)

    def refresh(self) -> None:
        self._user_id.setText(self._state.user_id)

    def _start(self) -> None:
        self._state.user_id = self._user_id.text().strip() or "local-player"
        self._on_start()

    def _statistics(self) -> None:
        self._state.user_id = self._user_id.text().strip() or "local-player"
        self._on_statistics()
