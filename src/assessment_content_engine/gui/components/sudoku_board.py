"""Interactive Sudoku board component."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QGridLayout, QWidget

from assessment_content_engine.gui.components.sudoku_cell import SudokuCell

Grid = tuple[tuple[int, ...], ...]
MutableGrid = list[list[int]]
Cell = tuple[int, int]


def _box_start(index: int) -> int:
    return (index // 3) * 3


def find_conflicts(grid: Grid) -> set[Cell]:
    """Return cells that conflict by row, column, or 3x3 box."""
    conflicts: set[Cell] = set()
    for row in range(9):
        conflicts.update(_duplicate_cells([(row, col, grid[row][col]) for col in range(9)]))
    for col in range(9):
        conflicts.update(_duplicate_cells([(row, col, grid[row][col]) for row in range(9)]))
    for row_start in range(0, 9, 3):
        for col_start in range(0, 9, 3):
            conflicts.update(
                _duplicate_cells(
                    [
                        (row, col, grid[row][col])
                        for row in range(row_start, row_start + 3)
                        for col in range(col_start, col_start + 3)
                    ]
                )
            )
    return conflicts


def is_complete_and_valid(grid: Grid) -> bool:
    """Return whether a Sudoku grid is filled and has no rule conflicts."""
    return all(value != 0 for row in grid for value in row) and not find_conflicts(grid)


def _duplicate_cells(cells: list[tuple[int, int, int]]) -> set[Cell]:
    positions_by_value: dict[int, list[Cell]] = {}
    for row, col, value in cells:
        if value == 0:
            continue
        positions_by_value.setdefault(value, []).append((row, col))

    duplicates: set[Cell] = set()
    for positions in positions_by_value.values():
        if len(positions) > 1:
            duplicates.update(positions)
    return duplicates


class SudokuBoard(QWidget):
    """Render and validate an interactive 9x9 Sudoku grid."""

    completed = Signal()
    changed = Signal(int)

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("SudokuBoard")
        self._cells: dict[Cell, SudokuCell] = {}
        self._selected: Cell | None = None
        self._paused = False

        layout = QGridLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self._layout = layout

    def load_grid(self, grid: Grid) -> None:
        """Render a new Sudoku puzzle grid."""
        self._clear()
        for row in range(9):
            for col in range(9):
                cell = SudokuCell(row, col, grid[row][col])
                cell.selected.connect(self._select_cell)
                cell.value_changed.connect(self._handle_value_changed)
                self._cells[(row, col)] = cell
                self._layout.addWidget(cell, row, col)
        self._selected = None
        self._paused = False
        self._update_visuals()

    def current_grid(self) -> Grid:
        """Return the current 9x9 grid."""
        rows: MutableGrid = [[0 for _ in range(9)] for _ in range(9)]
        for (row, col), cell in self._cells.items():
            rows[row][col] = cell.value
        return tuple(tuple(row) for row in rows)

    def set_selected_value(self, value: int) -> None:
        """Set a value on the selected editable cell."""
        if self._paused or self._selected is None:
            return
        self._cells[self._selected].set_value(value)

    def set_paused(self, paused: bool) -> None:
        """Disable board interaction while paused."""
        self._paused = paused
        for cell in self._cells.values():
            cell.setEnabled(not paused)

    def mistake_count(self) -> int:
        """Return the number of cells currently in conflict."""
        return len(find_conflicts(self.current_grid()))

    def _select_cell(self, row: int, col: int) -> None:
        if self._paused:
            return
        self._selected = (row, col)
        self._update_visuals()

    def _handle_value_changed(self) -> None:
        conflicts = find_conflicts(self.current_grid())
        self.changed.emit(len(conflicts))
        self._update_visuals()
        if is_complete_and_valid(self.current_grid()):
            for cell in self._cells.values():
                cell.set_visual_state(completed=True)
            self.completed.emit()

    def _update_visuals(self) -> None:
        grid = self.current_grid()
        conflicts = find_conflicts(grid)
        selected_value = (
            grid[self._selected[0]][self._selected[1]] if self._selected is not None else 0
        )
        for (row, col), cell in self._cells.items():
            related = False
            if self._selected is not None:
                selected_row, selected_col = self._selected
                related = (
                    row == selected_row
                    or col == selected_col
                    or (
                        _box_start(row) == _box_start(selected_row)
                        and _box_start(col) == _box_start(selected_col)
                    )
                    or (selected_value != 0 and grid[row][col] == selected_value)
                )
            cell.set_visual_state(
                selected=(row, col) == self._selected,
                related=related,
                conflict=(row, col) in conflicts,
                completed=False,
            )

    def _clear(self) -> None:
        while self._layout.count():
            item = self._layout.takeAt(0)
            if item is None:
                continue
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self._cells.clear()
