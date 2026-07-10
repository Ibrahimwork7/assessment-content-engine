"""Dialog helpers for the PySide6 GUI."""

from __future__ import annotations

from PySide6.QtWidgets import QMessageBox, QWidget


def show_error(parent: QWidget, title: str, message: str) -> None:
    """Show a polished error dialog."""
    QMessageBox.critical(parent, title, message)
