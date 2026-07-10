"""Reusable button components."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QPushButton


class AppButton(QPushButton):
    """Base application button with consistent interaction styling."""

    def __init__(self, text: str, *, variant: str) -> None:
        super().__init__(text)
        self.setProperty("variant", variant)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumWidth(150)


class PrimaryButton(AppButton):
    """Primary command button."""

    def __init__(self, text: str) -> None:
        super().__init__(text, variant="primary")


class GhostButton(AppButton):
    """Secondary command button."""

    def __init__(self, text: str) -> None:
        super().__init__(text, variant="ghost")
