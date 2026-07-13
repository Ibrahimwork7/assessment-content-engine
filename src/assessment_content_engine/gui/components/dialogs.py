"""Dialog helpers for the PySide6 GUI."""

from __future__ import annotations

from PySide6.QtWidgets import QApplication, QMessageBox, QWidget

INTERNAL_DIALOG_PROPERTY = "assessmentInternalDialogOpen"


def show_error(parent: QWidget, title: str, message: str) -> None:
    """Show a polished error dialog."""
    QMessageBox.critical(parent, title, message)


def confirm_finish(parent: QWidget) -> bool:
    """Ask whether the player wants to submit the active assessment."""
    application = QApplication.instance()
    previous_guard = (
        application.property(INTERNAL_DIALOG_PROPERTY)
        if isinstance(application, QApplication)
        else None
    )
    if isinstance(application, QApplication):
        application.setProperty(INTERNAL_DIALOG_PROPERTY, True)
    try:
        answer = QMessageBox.question(
            parent,
            "Finish Assessment",
            "Submit your answers and finish this assessment?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
    finally:
        if isinstance(application, QApplication):
            application.setProperty(INTERNAL_DIALOG_PROPERTY, previous_guard)
    return answer is QMessageBox.StandardButton.Yes
