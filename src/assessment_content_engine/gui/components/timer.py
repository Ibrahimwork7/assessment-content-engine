"""Reusable puzzle timer component."""

from __future__ import annotations

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class GameTimer(QWidget):
    """Visible elapsed-time component for puzzle screens."""

    def __init__(self) -> None:
        super().__init__()
        self._elapsed_seconds = 0
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._tick)
        self._label = QLabel("00:00")
        self._label.setObjectName("ScreenTitle")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._label)

    @property
    def elapsed_seconds(self) -> int:
        """Return elapsed seconds."""
        return self._elapsed_seconds

    def start(self) -> None:
        """Start counting from zero."""
        self._elapsed_seconds = 0
        self._label.setText("00:00")
        self._timer.start()

    def pause(self) -> None:
        """Pause counting, preserving the elapsed time."""
        self._timer.stop()

    def resume(self) -> None:
        """Resume counting from the preserved elapsed time."""
        self._timer.start()

    def stop(self) -> None:
        """Stop counting."""
        self._timer.stop()

    def _tick(self) -> None:
        self._elapsed_seconds += 1
        minutes, seconds = divmod(self._elapsed_seconds, 60)
        self._label.setText(f"{minutes:02d}:{seconds:02d}")
