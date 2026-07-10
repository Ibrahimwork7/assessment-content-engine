"""Executable entry point for the PySide6 desktop application."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from assessment_content_engine.gui.app import MainWindow
from assessment_content_engine.gui.themes.dark_theme import apply_dark_theme


def main() -> None:
    """Start the desktop GUI."""
    application = QApplication(sys.argv)
    application.setApplicationName("Assessment Content Engine")
    application.setOrganizationName("Assessment Content Engine")
    apply_dark_theme(application)

    window = MainWindow()
    window.show()
    raise SystemExit(application.exec())


if __name__ == "__main__":
    main()
