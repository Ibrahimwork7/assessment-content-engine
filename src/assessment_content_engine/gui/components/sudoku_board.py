"""Interactive Sudoku board component."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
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


def solve_grid(grid: Grid) -> Grid | None:
    """Return one valid solution for a loaded Sudoku grid."""
    board = [list(row) for row in grid]

    def candidates(row: int, col: int) -> list[int]:
        used = set(board[row])
        used.update(board[index][col] for index in range(9))
        row_start = _box_start(row)
        col_start = _box_start(col)
        used.update(
            board[r][c]
            for r in range(row_start, row_start + 3)
            for c in range(col_start, col_start + 3)
        )
        return [value for value in range(1, 10) if value not in used]

    def solve() -> bool:
        target: Cell | None = None
        target_values: list[int] = []
        for row in range(9):
            for col in range(9):
                if board[row][col] != 0:
                    continue
                values = candidates(row, col)
                if not values:
                    return False
                if target is None or len(values) < len(target_values):
                    target = (row, col)
                    target_values = values
        if target is None:
            return True
        row, col = target
        for value in target_values:
            board[row][col] = value
            if solve():
                return True
        board[row][col] = 0
        return False

    if not solve():
        return None
    return tuple(tuple(row) for row in board)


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
    mistake_made = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("SudokuBoard")
        self.setMinimumSize(560, 560)
        self._cells: dict[Cell, SudokuCell] = {}
        self._selected: Cell | None = None
        self._paused = False
        self._history: list[tuple[Cell, int, int]] = []
        self._last_grid: Grid | None = None
        self._record_history = True
        self._solution: Grid | None = None

        layout = QGridLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(0)
        self._layout = layout

    def load_grid(self, grid: Grid) -> None:
        """Render a new Sudoku puzzle grid."""
        self._clear()
        self._solution = solve_grid(grid)
        for row in range(9):
            for col in range(9):
                cell = SudokuCell(row, col, grid[row][col])
                cell.selected.connect(self._select_cell)
                cell.value_changed.connect(
                    lambda row=row, col=col: self._handle_value_changed(row, col)
                )
                cell.navigation_requested.connect(self._handle_navigation)
                self._cells[(row, col)] = cell
                self._layout.addWidget(cell, row, col)
        self._selected = next(
            (cell for cell, widget in self._cells.items() if not widget.fixed),
            None,
        )
        self._paused = False
        self._history = []
        self._last_grid = self.current_grid()
        self._update_visuals()
        if self._selected is not None:
            self._cells[self._selected].setFocus()

    def current_grid(self) -> Grid:
        """Return the current 9x9 grid."""
        rows: MutableGrid = [[0 for _ in range(9)] for _ in range(9)]
        for (row, col), cell in self._cells.items():
            rows[row][col] = cell.value
        return tuple(tuple(row) for row in rows)

    def notes_grid(self) -> tuple[tuple[tuple[int, ...], ...], ...]:
        """Return all current pencil marks in board coordinates."""
        return tuple(
            tuple(tuple(sorted(self._cells[(row, col)].notes())) for col in range(9))
            for row in range(9)
        )

    def set_selected_value(self, value: int) -> None:
        """Set a value on the selected editable cell."""
        if self._paused or self._selected is None:
            return
        self._cells[self._selected].set_value(value)

    def erase_selected(self) -> None:
        """Clear the selected editable cell, including any pencil-mark notes."""
        if self._paused or self._selected is None:
            return
        self._cells[self._selected].clear_notes()
        self.set_selected_value(0)

    def set_notes_mode(self, enabled: bool) -> None:
        """Switch every editable cell between confirmed-entry and notes entry."""
        for cell in self._cells.values():
            cell.notes_mode = enabled

    def toggle_note_on_selected(self, value: int) -> None:
        """Toggle a pencil mark on the selected empty cell."""
        if self._paused or self._selected is None:
            return
        self._cells[self._selected].toggle_note(value)

    def undo(self) -> bool:
        """Undo the most recent editable cell change."""
        if not self._history:
            return False
        cell, previous, _current = self._history.pop()
        self._selected = cell
        self._record_history = False
        try:
            self._cells[cell].set_value(previous)
        finally:
            self._record_history = True
        self._last_grid = self.current_grid()
        self._update_visuals()
        self.changed.emit(len(find_conflicts(self.current_grid())))
        return True

    def candidates_for_selected(self) -> set[int]:
        """Return legal candidate numbers for the selected empty cell."""
        if self._selected is None:
            return set()
        row, col = self._selected
        if self._cells[(row, col)].fixed or self._cells[(row, col)].value != 0:
            return set()

        grid = self.current_grid()
        used = set(grid[row])
        used.update(grid[r][col] for r in range(9))
        row_start = _box_start(row)
        col_start = _box_start(col)
        used.update(
            grid[r][c]
            for r in range(row_start, row_start + 3)
            for c in range(col_start, col_start + 3)
        )
        return {value for value in range(1, 10) if value not in used}

    def set_paused(self, paused: bool) -> None:
        """Disable board interaction while paused."""
        self._paused = paused
        for cell in self._cells.values():
            cell.setEnabled(not paused)

    def mistake_count(self) -> int:
        """Return the number of cells currently in conflict."""
        return len(find_conflicts(self.current_grid()))

    def correct_editable_count(self) -> int:
        """Return correctly filled editable cells without exposing feedback."""
        if self._solution is None:
            return 0
        return sum(
            not cell.fixed
            and cell.value != 0
            and cell.value == self._solution[row][col]
            for (row, col), cell in self._cells.items()
        )

    def _select_cell(self, row: int, col: int) -> None:
        if self._paused:
            return
        self._selected = (row, col)
        self._update_visuals()

    def _handle_value_changed(self, row: int, col: int) -> None:
        previous_grid = self._last_grid
        current_grid = self.current_grid()
        previous = current = current_grid[row][col]
        if self._record_history and previous_grid is not None:
            previous = previous_grid[row][col]
            current = current_grid[row][col]
            if previous != current:
                self._history.append(((row, col), previous, current))
        self._last_grid = current_grid
        if (
            current != 0
            and self._solution is not None
            and current == self._solution[row][col]
        ):
            self._remove_peer_notes(row, col, current)
        conflicts = find_conflicts(self.current_grid())
        self.changed.emit(len(conflicts))
        if (
            self._record_history
            and previous != current
            and current != 0
            and (row, col) in conflicts
        ):
            self.mistake_made.emit()
        self._update_visuals()
        if is_complete_and_valid(self.current_grid()):
            for cell in self._cells.values():
                cell.set_visual_state(completed=True)
            self.completed.emit()

    def _handle_navigation(self, row: int, col: int, key: int) -> None:
        if self._paused:
            return
        d_row, d_col = {
            int(Qt.Key.Key_Left): (0, -1),
            int(Qt.Key.Key_Right): (0, 1),
            int(Qt.Key.Key_Up): (-1, 0),
            int(Qt.Key.Key_Down): (1, 0),
        }.get(key, (0, 0))
        target = (row + d_row, col + d_col)
        if target not in self._cells:
            return
        self._selected = target
        self._cells[target].setFocus()
        self._update_visuals()

    def _remove_peer_notes(self, row: int, col: int, value: int) -> None:
        peers = {(row, index) for index in range(9)}
        peers.update((index, col) for index in range(9))
        row_start = _box_start(row)
        col_start = _box_start(col)
        peers.update(
            (r, c)
            for r in range(row_start, row_start + 3)
            for c in range(col_start, col_start + 3)
        )
        peers.discard((row, col))
        for peer in peers:
            cell = self._cells[peer]
            if cell.value == 0:
                cell.remove_note(value)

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
                )
            cell.set_visual_state(
                selected=(row, col) == self._selected,
                related=related,
                matching=selected_value != 0 and grid[row][col] == selected_value,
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
