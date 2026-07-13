"""Dialog helpers for the PySide6 GUI."""

from __future__ import annotations

from PySide6.QtWidgets import QMessageBox, QWidget


def show_error(parent: QWidget, title: str, message: str) -> None:
    """Show a polished error dialog."""
    QMessageBox.critical(parent, title, message)


def confirm_finish(parent: QWidget) -> bool:
    """Ask whether the player wants to submit the active assessment."""
    answer = QMessageBox.question(
        parent,
        "Finish Assessment",
        "Submit your answers and finish this assessment?",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No,
    )
    return answer is QMessageBox.StandardButton.Yes
