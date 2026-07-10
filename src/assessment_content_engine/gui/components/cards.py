"""Reusable card components."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QFrame, QGraphicsDropShadowEffect, QLabel, QVBoxLayout


class GlassCard(QFrame):
    """Premium translucent card surface."""

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("GlassCard")
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(36)
        shadow.setOffset(0, 14)
        shadow.setColor(Qt.GlobalColor.black)
        self.setGraphicsEffect(shadow)


class PanelCard(GlassCard):
    """Reusable elevated panel for premium screen composition."""

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("GlassCard")


class _ChoiceCard(QFrame):
    """Clickable premium card used for high-level choices."""

    def __init__(
        self,
        *,
        title: str,
        subtitle: str,
        badge: str,
        accent: str = "default",
        on_click: Callable[[], None],
    ) -> None:
        super().__init__()
        self._on_click = on_click
        self.setObjectName("Card")
        self.setProperty("accent", accent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(190)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(24)
        shadow.setOffset(0, 10)
        shadow.setColor(Qt.GlobalColor.black)
        self.setGraphicsEffect(shadow)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 24, 26, 24)
        layout.setSpacing(14)

        badge_label = QLabel(badge)
        badge_label.setObjectName("Badge")
        title_label = QLabel(title)
        title_label.setObjectName("SectionTitle")
        subtitle_label = QLabel(subtitle)
        subtitle_label.setObjectName("Muted")
        subtitle_label.setWordWrap(True)

        layout.addWidget(badge_label)
        layout.addWidget(title_label)
        layout.addWidget(subtitle_label)
        layout.addStretch(1)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        super().mouseReleaseEvent(event)
        self._on_click()


class GameCard(_ChoiceCard):
    """Game selection card with game-specific accent styling."""


class DifficultyCard(_ChoiceCard):
    """Difficulty selection card that inherits the selected game's accent."""


class SelectableCard(_ChoiceCard):
    """Backward-compatible choice card name."""
