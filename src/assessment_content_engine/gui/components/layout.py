"""Reusable layout primitives for GUI screens."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class Header(QWidget):
    """Consistent screen heading with title and supporting copy."""

    def __init__(self, title: str, subtitle: str, *, kicker: str | None = None) -> None:
        super().__init__()
        self._kicker = QLabel(kicker or "")
        self._kicker.setObjectName("HeroKicker")
        self._kicker.setVisible(kicker is not None)
        self._title = QLabel(title)
        self._title.setObjectName("ScreenTitle")
        self._subtitle = QLabel(subtitle)
        self._subtitle.setObjectName("Muted")
        self._subtitle.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 10)
        layout.setSpacing(8)
        layout.addWidget(self._kicker)
        layout.addWidget(self._title)
        layout.addWidget(self._subtitle)

    def set_title(self, title: str) -> None:
        """Update the header title."""
        self._title.setText(title)

    def set_subtitle(self, subtitle: str) -> None:
        """Update the header supporting copy."""
        self._subtitle.setText(subtitle)


def configure_screen_layout(layout: QVBoxLayout) -> None:
    """Apply standard spacious margins and rhythm to a screen layout."""
    layout.setContentsMargins(76, 56, 76, 56)
    layout.setSpacing(26)
    layout.setAlignment(Qt.AlignmentFlag.AlignTop)


class ScreenHeader(Header):
    """Backward-compatible header name."""
