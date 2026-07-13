"""Sudoku cell widget."""

from __future__ import annotations

from PySide6.QtCore import QRegularExpression, Qt, Signal
from PySide6.QtGui import (
    QFocusEvent,
    QKeyEvent,
    QMouseEvent,
    QRegularExpressionValidator,
    QResizeEvent,
)
from PySide6.QtWidgets import QGridLayout, QLabel, QLineEdit, QWidget


class SudokuCell(QLineEdit):
    """Single Sudoku board cell with a confirmed value or pencil-mark notes."""

    selected = Signal(int, int)
    value_changed = Signal()
    navigation_requested = Signal(int, int, int)

    def __init__(self, row: int, col: int, value: int) -> None:
        super().__init__(str(value) if value else "")
        self.row = row
        self.col = col
        self.fixed = value != 0
        self.notes_mode = False
        self._notes: set[int] = set()
        self._selected = False
        self._related = False
        self._matching = False
        self._conflict = False
        self._completed = False

        self.setMaxLength(1)
        self.setValidator(QRegularExpressionValidator(QRegularExpression("[1-9]?"), self))
        self.setAlignment(self.alignment().AlignCenter)
        self.setObjectName("SudokuCell")
        self.setReadOnly(self.fixed)
        self.setProperty("fixed", self.fixed)
        self.setProperty("boxRight", col in (2, 5))
        self.setProperty("boxBottom", row in (2, 5))

        self._notes_overlay = self._build_notes_overlay()
        self._refresh_properties()

    # --- confirmed value ---------------------------------------------------

    @property
    def value(self) -> int:
        """Return the numeric cell value, or zero when empty."""
        text = self.text()
        return int(text) if text.isdigit() else 0

    def set_value(self, value: int) -> None:
        """Set an editable cell value. A confirmed value clears any notes."""
        if self.fixed:
            return
        if not 0 <= value <= 9:
            return
        self.setText(str(value) if value else "")
        if value:
            self._notes.clear()
        self._update_notes_display()
        self.value_changed.emit()

    # --- pencil-mark notes -------------------------------------------------

    def notes(self) -> set[int]:
        """Return the current pencil-mark notes."""
        return set(self._notes)

    def toggle_note(self, value: int) -> None:
        """Toggle a pencil mark. Ignored on fixed cells or cells with a value."""
        if self.fixed or self.value != 0:
            return
        if value in self._notes:
            self._notes.discard(value)
        else:
            self._notes.add(value)
        self._update_notes_display()

    def clear_notes(self) -> None:
        """Remove all pencil marks from this cell."""
        if self._notes:
            self._notes.clear()
            self._update_notes_display()

    def remove_note(self, value: int) -> None:
        """Remove one pencil mark without changing the confirmed value."""
        if value in self._notes:
            self._notes.discard(value)
            self._update_notes_display()

    def _build_notes_overlay(self) -> QWidget:
        overlay = QWidget(self)
        overlay.setObjectName("SudokuNotesOverlay")
        overlay.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        layout = QGridLayout(overlay)
        layout.setContentsMargins(3, 2, 3, 2)
        layout.setSpacing(0)
        self._note_labels: dict[int, QLabel] = {}
        for number in range(1, 10):
            label = QLabel("")
            label.setObjectName("SudokuNote")
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
            self._note_labels[number] = label
            layout.addWidget(label, (number - 1) // 3, (number - 1) % 3)
        overlay.hide()
        return overlay

    def _update_notes_display(self) -> None:
        for number, label in self._note_labels.items():
            label.setText(str(number) if number in self._notes else "")
        self._notes_overlay.setVisible(self.value == 0 and bool(self._notes))

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._notes_overlay.setGeometry(0, 0, self.width(), self.height())

    # --- visual state ------------------------------------------------------

    def set_visual_state(
        self,
        *,
        selected: bool = False,
        related: bool = False,
        matching: bool = False,
        conflict: bool = False,
        completed: bool = False,
    ) -> None:
        """Update visual state properties used by the theme."""
        self._selected = selected
        self._related = related
        self._matching = matching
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
        text = event.text()
        key = event.key()
        if key in (
            Qt.Key.Key_Left,
            Qt.Key.Key_Right,
            Qt.Key.Key_Up,
            Qt.Key.Key_Down,
        ):
            self.navigation_requested.emit(self.row, self.col, int(key))
            event.accept()
            return
        if self.fixed:
            event.ignore()
            return
        if text in {"1", "2", "3", "4", "5", "6", "7", "8", "9"}:
            if self.notes_mode and self.value == 0:
                self.toggle_note(int(text))
                return
            self.setText(text)
            self._notes.clear()
            self._update_notes_display()
            self.value_changed.emit()
            return
        if key in (16777219, 16777223):  # Backspace, Delete
            if self.value != 0:
                self.clear()
            else:
                self._notes.clear()
            self._update_notes_display()
            self.value_changed.emit()
            return
        if text:
            event.accept()
            return
        super().keyPressEvent(event)

    def _refresh_properties(self) -> None:
        self.setProperty("selected", self._selected)
        self.setProperty("related", self._related)
        self.setProperty("matching", self._matching)
        self.setProperty("conflict", self._conflict)
        self.setProperty("completed", self._completed)
        self.style().unpolish(self)
        self.style().polish(self)
