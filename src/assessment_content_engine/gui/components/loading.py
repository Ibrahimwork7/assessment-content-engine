"""Loading components for GUI screens."""

from __future__ import annotations

from PySide6.QtWidgets import QProgressBar


class LoadingIndicator(QProgressBar):
    """Indeterminate premium loading indicator."""

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("LoadingIndicator")
        self.setRange(0, 0)
        self.setTextVisible(False)
