"""Crossword cell widget."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFocusEvent, QFont, QKeyEvent, QMouseEvent
from PySide6.QtWidgets import QLabel, QLineEdit


class CrosswordCell(QLineEdit):
    """Single crossword cell with a small clue number and visual state properties."""

    selected = Signal(int, int)
    value_changed = Signal(int, int, str)
    navigation_requested = Signal(int, int, int)

    def __init__(
        self,
        row: int,
        col: int,
        *,
        black: bool = False,
        size: int = 52,
    ) -> None:
        super().__init__()
        self.row = row
        self.col = col
        self.black = black
        self.number: int | None = None
        self._selected = False
        self._highlighted = False
        self._conflict = False
        self._completed = False

        self.setObjectName("CrosswordCell")
        self.setFixedSize(size, size)
        answer_font = QFont(self.font())
        answer_font.setPixelSize(max(22, size // 2))
        answer_font.setWeight(QFont.Weight.Bold)
        self.setFont(answer_font)
        self.setMaxLength(1)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setTextMargins(0, 10, 0, 0)
        self.setReadOnly(black)
        self.setEnabled(not black)
        self.setProperty("black", black)

        # Small clue number pinned to the upper-left corner, above the letter.
        self._number_label = QLabel("", self)
        self._number_label.setObjectName("CrosswordNumber")
        self._number_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        number_font = QFont("Segoe UI")
        number_font.setPixelSize(11)
        number_font.setWeight(QFont.Weight.DemiBold)
        self._number_label.setFont(number_font)
        self._number_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop
        )
        self._number_label.setGeometry(4, 2, 28, 18)
        self._number_label.hide()

        self._refresh_properties()

    def set_number(self, number: int | None) -> None:
        """Show a clue number in the corner of a word's starting cell."""
        self.number = number
        if number is None:
            self._number_label.hide()
        else:
            self._number_label.setText(str(number))
            self._number_label.show()
            self._number_label.raise_()

    @property
    def value(self) -> str:
        """Return the uppercase letter in this cell, if any."""
        return self.text().upper()

    def set_visual_state(
        self,
        *,
        selected: bool = False,
        highlighted: bool = False,
        conflict: bool = False,
        completed: bool = False,
    ) -> None:
        """Update visual state properties used by the theme."""
        self._selected = selected
        self._highlighted = highlighted
        self._conflict = conflict
        self._completed = completed
        self._refresh_properties()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        super().mousePressEvent(event)
        if not self.black:
            self.selected.emit(self.row, self.col)

    def focusInEvent(self, event: QFocusEvent) -> None:
        super().focusInEvent(event)
        if not self.black:
            self.selected.emit(self.row, self.col)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if self.black:
            event.ignore()
            return

        key = event.key()
        text = event.text().upper()
        if len(text) == 1 and "A" <= text <= "Z":
            self.setText(text)
            self.value_changed.emit(self.row, self.col, text)
            return
        if key in (
            Qt.Key.Key_Backspace,
            Qt.Key.Key_Delete,
            Qt.Key.Key_Left,
            Qt.Key.Key_Right,
            Qt.Key.Key_Up,
            Qt.Key.Key_Down,
            Qt.Key.Key_Tab,
            Qt.Key.Key_Backtab,
        ):
            self.navigation_requested.emit(self.row, self.col, int(key))
            return
        super().keyPressEvent(event)

    def _refresh_properties(self) -> None:
        self.setProperty("selected", self._selected)
        self.setProperty("highlighted", self._highlighted)
        self.setProperty("conflict", self._conflict)
        self.setProperty("completed", self._completed)
        style = self.style()
        style.unpolish(self)
        style.polish(self)
