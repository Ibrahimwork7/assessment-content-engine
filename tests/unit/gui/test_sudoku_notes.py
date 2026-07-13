"""Tests for the Sudoku pencil-mark (Notes) system."""

from __future__ import annotations

from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from assessment_content_engine.gui.components.sudoku_board import SudokuBoard
from assessment_content_engine.gui.components.sudoku_cell import SudokuCell

EMPTY_GRID = tuple(tuple(0 for _ in range(9)) for _ in range(9))


def test_toggle_note_adds_and_removes(qapp: QApplication) -> None:
    cell = SudokuCell(0, 0, 0)
    cell.toggle_note(4)
    cell.toggle_note(8)
    assert cell.notes() == {4, 8}
    cell.toggle_note(4)
    assert cell.notes() == {8}


def test_confirmed_value_clears_notes(qapp: QApplication) -> None:
    cell = SudokuCell(0, 0, 0)
    cell.toggle_note(2)
    cell.toggle_note(5)
    cell.set_value(7)
    assert cell.value == 7
    assert cell.notes() == set()


def test_removing_value_allows_notes_again(qapp: QApplication) -> None:
    cell = SudokuCell(0, 0, 0)
    cell.set_value(7)
    cell.set_value(0)  # remove the confirmed value
    cell.toggle_note(3)
    assert cell.notes() == {3}


def test_fixed_cell_rejects_notes(qapp: QApplication) -> None:
    cell = SudokuCell(0, 0, 5)  # given -> fixed
    cell.toggle_note(4)
    assert cell.notes() == set()


def test_keyboard_ignores_non_one_to_nine_input(qapp: QApplication) -> None:
    cell = SudokuCell(0, 0, 0)
    cell.show()
    cell.setFocus()

    QTest.keyClicks(cell, "a !0.")
    assert cell.text() == ""

    QTest.keyClicks(cell, "7")
    assert cell.value == 7


def test_notes_ignored_when_cell_has_value(qapp: QApplication) -> None:
    cell = SudokuCell(0, 0, 0)
    cell.set_value(5)
    cell.toggle_note(4)
    assert cell.notes() == set()


def test_board_notes_mode_toggles_pencil_marks(qapp: QApplication) -> None:
    board = SudokuBoard()
    board.load_grid(EMPTY_GRID)
    board.set_notes_mode(True)
    assert all(cell.notes_mode for cell in board._cells.values())
    board._select_cell(0, 0)
    board.toggle_note_on_selected(4)
    board.toggle_note_on_selected(6)
    assert board._cells[(0, 0)].notes() == {4, 6}
    # Notes do not change the grid used for validation/completion.
    assert board.current_grid()[0][0] == 0


def test_erase_clears_notes(qapp: QApplication) -> None:
    board = SudokuBoard()
    board.load_grid(EMPTY_GRID)
    board._select_cell(0, 0)
    board.toggle_note_on_selected(4)
    board.erase_selected()
    assert board._cells[(0, 0)].notes() == set()
