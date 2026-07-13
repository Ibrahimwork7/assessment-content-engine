"""Interactive Crossword board component."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QGridLayout, QWidget

from assessment_content_engine.domain import CrosswordClue, CrosswordPuzzle, Direction
from assessment_content_engine.gui.components.crossword_cell import CrosswordCell

Cell = tuple[int, int]
ClueKey = tuple[int, str]
_MAX_BOARD_PIXELS = 760
_MAX_CELL_SIZE = 56
_MIN_CELL_SIZE = 42
_GRID_MARGIN = 6
_GRID_SPACING = 3


def clue_key(clue: CrosswordClue) -> ClueKey:
    """Return the stable UI key for a clue."""
    return (clue.number, clue.direction.value)


def filled_answer(clue: CrosswordClue, values: dict[Cell, str]) -> str:
    """Return the current answer string for a clue."""
    return "".join(values.get(cell, "") for cell in clue.cells())


def clue_is_solved(clue: CrosswordClue, values: dict[Cell, str]) -> bool:
    """Return whether every cell in a clue matches its answer."""
    return filled_answer(clue, values) == clue.answer


class CrosswordBoard(QWidget):
    """Render an interactive crossword grid and track UI validation state."""

    active_clue_changed = Signal(int, str)
    changed = Signal(int, int, int)
    completed = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("CrosswordBoard")
        self._cells: dict[Cell, CrosswordCell] = {}
        self._letters: dict[Cell, str] = {}
        self._cell_clues: dict[Cell, list[CrosswordClue]] = {}
        self._clues: tuple[CrosswordClue, ...] = ()
        self._active_clue: CrosswordClue | None = None
        self._selected: Cell | None = None
        self._paused = False

        layout = QGridLayout(self)
        layout.setContentsMargins(_GRID_MARGIN, _GRID_MARGIN, _GRID_MARGIN, _GRID_MARGIN)
        layout.setSpacing(_GRID_SPACING)
        self._layout = layout

    @property
    def active_clue(self) -> CrosswordClue | None:
        """Return the currently highlighted clue."""
        return self._active_clue

    def load_puzzle(self, puzzle: CrosswordPuzzle) -> None:
        """Render a new crossword puzzle."""
        self._clear()
        self._clues = puzzle.clues
        dimension = max(puzzle.rows, puzzle.cols)
        available = _MAX_BOARD_PIXELS - 12 - 3 * max(dimension - 1, 0)
        cell_size = max(
            _MIN_CELL_SIZE,
            min(_MAX_CELL_SIZE, available // dimension),
        )
        for clue in puzzle.clues:
            for clue_cell, letter in zip(clue.cells(), clue.answer, strict=True):
                self._letters[clue_cell] = letter
                self._cell_clues.setdefault(clue_cell, []).append(clue)

        for row in range(puzzle.rows):
            for col in range(puzzle.cols):
                cell_id = (row, col)
                widget = CrosswordCell(
                    row,
                    col,
                    black=cell_id not in self._letters,
                    size=cell_size,
                )
                widget.selected.connect(self._select_cell)
                widget.value_changed.connect(self._handle_value_changed)
                widget.navigation_requested.connect(self._handle_navigation)
                self._cells[cell_id] = widget
                self._layout.addWidget(widget, row, col)

        board_width = (
            puzzle.cols * cell_size
            + max(puzzle.cols - 1, 0) * _GRID_SPACING
            + _GRID_MARGIN * 2
        )
        board_height = (
            puzzle.rows * cell_size
            + max(puzzle.rows - 1, 0) * _GRID_SPACING
            + _GRID_MARGIN * 2
        )
        self.setFixedSize(board_width, board_height)
        self.updateGeometry()

        # Number each clue's starting cell (across and down starting together share one number).
        for clue in puzzle.clues:
            start = clue.cells()[0]
            cell = self._cells.get(start)
            if cell is not None and cell.number is None:
                cell.set_number(clue.number)

        self._paused = False
        self._selected = None
        self._active_clue = puzzle.clues[0] if puzzle.clues else None
        if self._active_clue is not None:
            self._selected = self._active_clue.cells()[0]
            self._cells[self._selected].setFocus()
            self.active_clue_changed.emit(
                self._active_clue.number,
                self._active_clue.direction.value,
            )
        self._update_visuals()
        self._emit_changed()

    def values(self) -> dict[Cell, str]:
        """Return current filled letters for active cells."""
        return {
            cell: widget.value
            for cell, widget in self._cells.items()
            if cell in self._letters and widget.value
        }

    def conflict_cells(self) -> set[Cell]:
        """Return cells whose entered letter does not match the puzzle answer."""
        return {
            cell
            for cell, value in self.values().items()
            if value and value != self._letters[cell]
        }

    def completed_clues(self) -> set[ClueKey]:
        """Return solved clue keys."""
        values = self.values()
        return {clue_key(clue) for clue in self._clues if clue_is_solved(clue, values)}

    def correct_letter_count(self) -> int:
        """Return the number of entered letters that match their answers."""
        return sum(
            value == self._letters[cell]
            for cell, value in self.values().items()
        )

    def playable_cell_count(self) -> int:
        """Return the number of answer cells in the board."""
        return len(self._letters)

    def select_clue(self, clue: CrosswordClue) -> None:
        """Select and highlight a clue."""
        if self._paused:
            return
        self._active_clue = clue
        self._selected = clue.cells()[0]
        self._cells[self._selected].setFocus()
        self.active_clue_changed.emit(clue.number, clue.direction.value)
        self._update_visuals()

    def set_paused(self, paused: bool) -> None:
        """Disable board interaction while paused."""
        self._paused = paused
        for cell, widget in self._cells.items():
            if cell in self._letters:
                widget.setEnabled(not paused)

    def _select_cell(self, row: int, col: int) -> None:
        if self._paused:
            return
        cell = (row, col)
        clues = self._cell_clues.get(cell, [])
        if not clues:
            return
        self._selected = cell
        if self._active_clue not in clues:
            self._active_clue = clues[0]
            self.active_clue_changed.emit(
                self._active_clue.number,
                self._active_clue.direction.value,
            )
        self._update_visuals()

    def _handle_value_changed(self, row: int, col: int, _letter: str) -> None:
        self._selected = (row, col)
        self._advance(1)
        self._update_visuals()
        self._emit_changed()
        if self._is_completed():
            for cell in self._letters:
                self._cells[cell].set_visual_state(completed=True)
            self.completed.emit()

    def _handle_navigation(self, row: int, col: int, key: int) -> None:
        if self._paused:
            return
        self._selected = (row, col)
        if key == int(Qt.Key.Key_Backspace):
            self._cells[(row, col)].clear()
            self._advance(-1)
        elif key == int(Qt.Key.Key_Delete):
            self._cells[(row, col)].clear()
        elif key == int(Qt.Key.Key_Left):
            self._move_to((row, col - 1), Direction.ACROSS)
        elif key == int(Qt.Key.Key_Right):
            self._move_to((row, col + 1), Direction.ACROSS)
        elif key == int(Qt.Key.Key_Up):
            self._move_to((row - 1, col), Direction.DOWN)
        elif key == int(Qt.Key.Key_Down):
            self._move_to((row + 1, col), Direction.DOWN)
        elif key == int(Qt.Key.Key_Tab):
            self._select_relative_clue(1)
        elif key == int(Qt.Key.Key_Backtab):
            self._select_relative_clue(-1)
        self._update_visuals()
        self._emit_changed()

    def _move_to(self, cell: Cell, direction: Direction) -> None:
        if cell not in self._letters:
            return
        self._selected = cell
        clues = self._cell_clues.get(cell, [])
        directional = [clue for clue in clues if clue.direction is direction]
        self._active_clue = directional[0] if directional else clues[0]
        self._cells[cell].setFocus()
        self.active_clue_changed.emit(
            self._active_clue.number,
            self._active_clue.direction.value,
        )

    def _advance(self, step: int) -> None:
        if self._active_clue is None or self._selected is None:
            return
        cells = self._active_clue.cells()
        try:
            index = cells.index(self._selected)
        except ValueError:
            return
        next_index = index + step
        if 0 <= next_index < len(cells):
            self._selected = cells[next_index]
            self._cells[self._selected].setFocus()

    def _select_relative_clue(self, step: int) -> None:
        if not self._clues:
            return
        if self._active_clue is None:
            self.select_clue(self._clues[0])
            return
        index = self._clues.index(self._active_clue)
        self.select_clue(self._clues[(index + step) % len(self._clues)])

    def _update_visuals(self) -> None:
        conflicts = self.conflict_cells()
        completed = self.completed_clues()
        active_cells = set(self._active_clue.cells()) if self._active_clue else set()
        for cell, widget in self._cells.items():
            widget.set_visual_state(
                selected=cell == self._selected,
                highlighted=cell in active_cells,
                conflict=cell in conflicts,
                completed=any(
                    clue_key(clue) in completed for clue in self._cell_clues.get(cell, [])
                ),
            )

    def _emit_changed(self) -> None:
        self.changed.emit(len(self.conflict_cells()), len(self.completed_clues()), len(self._clues))

    def _is_completed(self) -> bool:
        return len(self.completed_clues()) == len(self._clues) and not self.conflict_cells()

    def _clear(self) -> None:
        while self._layout.count():
            item = self._layout.takeAt(0)
            if item is None:
                continue
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self._cells.clear()
        self._letters.clear()
        self._cell_clues.clear()
