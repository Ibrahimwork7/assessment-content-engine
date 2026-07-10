"""Sudoku cell widget."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtGui import QFocusEvent, QKeyEvent, QMouseEvent
from PySide6.QtWidgets import QLineEdit


class SudokuCell(QLineEdit):
    """Single Sudoku board cell with visual state properties."""

    selected = Signal(int, int)
    value_changed = Signal()

    def __init__(self, row: int, col: int, value: int) -> None:
        super().__init__(str(value) if value else "")
        self.row = row
        self.col = col
        self.fixed = value != 0
        self._selected = False
        self._related = False
        self._conflict = False
        self._completed = False

        self.setMaxLength(1)
        self.setAlignment(self.alignment().AlignCenter)
        self.setReadOnly(self.fixed)
        self.setProperty("fixed", self.fixed)
        self._refresh_properties()

    @property
    def value(self) -> int:
        """Return the numeric cell value, or zero when empty."""
        text = self.text()
        return int(text) if text.isdigit() else 0

    def set_value(self, value: int) -> None:
        """Set an editable cell value."""
        if self.fixed:
            return
        self.setText(str(value) if value else "")
        self.value_changed.emit()

    def set_visual_state(
        self,
        *,
        selected: bool = False,
        related: bool = False,
        conflict: bool = False,
        completed: bool = False,
    ) -> None:
        """Update visual state properties used by the theme."""
        self._selected = selected
        self._related = related
        self._conflict = conflict
        self._completed = completed
        self._refresh_properties()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        super().mousePressEvent(event)
        self.selected.emit(self.row, self.col)

    def focusInEvent(self, event: QFocusEvent) -> None:
        super().focusInEvent(event)
        self.selected.emit(self.row, self.col)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if self.fixed:
            event.ignore()
            return

        text = event.text()
        key = event.key()
        if text in {"1", "2", "3", "4", "5", "6", "7", "8", "9"}:
            self.setText(text)
            self.value_changed.emit()
            return
        if key in (16777219, 16777223):  # Backspace, Delete
            self.clear()
            self.value_changed.emit()
            return
        super().keyPressEvent(event)

    def _refresh_properties(self) -> None:
        self.setProperty("selected", self._selected)
        self.setProperty("related", self._related)
        self.setProperty("conflict", self._conflict)
        self.setProperty("completed", self._completed)
        self.style().unpolish(self)
        self.style().polish(self)
