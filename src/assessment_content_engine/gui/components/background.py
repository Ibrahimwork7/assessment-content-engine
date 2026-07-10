"""Background primitives for premium GUI screens."""

from __future__ import annotations

from PySide6.QtWidgets import QWidget


class GradientBackground(QWidget):
    """Reusable midnight gradient screen background."""

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("GradientBackground")
