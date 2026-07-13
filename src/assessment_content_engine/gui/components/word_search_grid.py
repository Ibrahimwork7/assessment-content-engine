"""Interactive Word Search letter grid component.

UI only: renders the letter grid, supports click-and-drag straight-line
selection in all eight directions, and highlights selected / found / invalid
cells. It emits the geometric cell path of a completed drag and knows nothing
about which words are valid — word matching is the view's responsibility.
"""

from __future__ import annotations

from functools import partial

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QGridLayout, QLabel, QWidget

Cell = tuple[int, int]
Grid = tuple[tuple[str, ...], ...]

_INVALID_FLASH_MS = 260
_MAX_GRID_PIXELS = 680
_MAX_CELL_SIZE = 56
_MIN_CELL_SIZE = 34


def _sign(value: int) -> int:
    return (value > 0) - (value < 0)


def line_between(anchor: Cell, target: Cell) -> list[Cell]:
    """Return the straight line of cells from anchor to target.

    Valid lines are horizontal, vertical, or 45-degree diagonal. Any other
    shape collapses to just the anchor cell (selection stays put until the
    pointer aligns to a legal direction).
    """
    row0, col0 = anchor
    row1, col1 = target
    d_row, d_col = row1 - row0, col1 - col0
    if d_row == 0 and d_col == 0:
        return [anchor]
    if d_row == 0 or d_col == 0 or abs(d_row) == abs(d_col):
        steps = max(abs(d_row), abs(d_col))
        step_row, step_col = _sign(d_row), _sign(d_col)
        return [(row0 + step_row * i, col0 + step_col * i) for i in range(steps + 1)]
    return [anchor]


class WordSearchCell(QLabel):
    """A single letter cell with selected / found / invalid visual states."""

    def __init__(self, row: int, col: int, letter: str, *, size: int = 48) -> None:
        super().__init__(letter)
        self.row = row
        self.col = col
        self._selected = False
        self._found = False
        self._invalid = False
        self.setObjectName("WordSearchCell")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFixedSize(size, size)
        self.setStyleSheet(f"font-size: {max(18, size // 2)}px;")
        # Let the parent grid receive the mouse events for drag selection.
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._refresh()

    def set_selected(self, selected: bool) -> None:
        self._selected = selected
        self._refresh()

    def set_found(self, found: bool) -> None:
        self._found = found
        self._refresh()

    def set_invalid(self, invalid: bool) -> None:
        self._invalid = invalid
        self._refresh()

    def _refresh(self) -> None:
        self.setProperty("selected", self._selected)
        self.setProperty("found", self._found)
        self.setProperty("invalid", self._invalid)
        style = self.style()
        style.unpolish(self)
        style.polish(self)


class WordSearchGrid(QWidget):
    """Render an interactive letter grid and emit drag selections."""

    selection_made = Signal(list)

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("WordSearchGrid")
        self._cells: dict[Cell, WordSearchCell] = {}
        self._anchor: Cell | None = None
        self._selection: list[Cell] = []
        self._paused = False

        layout = QGridLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)
        self._layout = layout

    def load_grid(self, grid: Grid) -> None:
        """Render a new letter grid."""
        self._clear()
        dimension = max((len(row) for row in grid), default=0)
        spacing = 5 if dimension <= 12 else 3
        available = _MAX_GRID_PIXELS - 16 - spacing * max(dimension - 1, 0)
        cell_size = max(
            _MIN_CELL_SIZE,
            min(_MAX_CELL_SIZE, available // dimension if dimension else _MAX_CELL_SIZE),
        )
        self._layout.setSpacing(spacing)
        for row, letters in enumerate(grid):
            for col, letter in enumerate(letters):
                cell = WordSearchCell(row, col, letter, size=cell_size)
                self._cells[(row, col)] = cell
                self._layout.addWidget(cell, row, col)
        self._anchor = None
        self._selection = []
        self._paused = False

    def mark_found(self, cells: list[Cell]) -> None:
        """Permanently highlight the cells of a found word."""
        for cell in cells:
            if cell in self._cells:
                self._cells[cell].set_found(True)
        self._clear_selection()

    def flash_invalid(self, cells: list[Cell]) -> None:
        """Briefly flag an incorrect selection, then clear it."""
        for cell in cells:
            if cell in self._cells:
                self._cells[cell].set_invalid(True)
        QTimer.singleShot(_INVALID_FLASH_MS, partial(self._clear_invalid, list(cells)))

    def set_paused(self, paused: bool) -> None:
        """Disable interaction while paused."""
        self._paused = paused
        if paused:
            self._clear_selection()
            self._anchor = None

    # --- mouse-driven drag selection ---------------------------------------

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if self._paused:
            return
        cell = self._cell_at(event)
        if cell is None:
            return
        self._anchor = cell
        self._set_selection([cell])

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._paused or self._anchor is None:
            return
        cell = self._cell_at(event)
        if cell is None:
            return
        self._set_selection(line_between(self._anchor, cell))

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._paused or self._anchor is None:
            return
        path = list(self._selection)
        self._anchor = None
        self._clear_selection()
        if len(path) >= 2:
            self.selection_made.emit(path)

    # --- helpers -----------------------------------------------------------

    def _cell_at(self, event: QMouseEvent) -> Cell | None:
        point = event.position().toPoint()
        for cell, widget in self._cells.items():
            if widget.geometry().contains(point):
                return cell
        return None

    def _set_selection(self, cells: list[Cell]) -> None:
        self._clear_selection()
        self._selection = cells
        for cell in cells:
            self._cells[cell].set_selected(True)

    def _clear_selection(self) -> None:
        for cell in self._selection:
            if cell in self._cells:
                self._cells[cell].set_selected(False)
        self._selection = []

    def _clear_invalid(self, cells: list[Cell]) -> None:
        for cell in cells:
            if cell in self._cells:
                self._cells[cell].set_invalid(False)

    def _clear(self) -> None:
        while self._layout.count():
            item = self._layout.takeAt(0)
            if item is None:
                continue
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self._cells.clear()
