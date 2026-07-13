"""Tests for the Sudoku board component (validation logic and widget behavior)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from assessment_content_engine.gui.components.sudoku_board import (
    SudokuBoard,
    find_conflicts,
    is_complete_and_valid,
    solve_grid,
)

Grid = tuple[tuple[int, ...], ...]

SOLVED = (
    (5, 3, 4, 6, 7, 8, 9, 1, 2),
    (6, 7, 2, 1, 9, 5, 3, 4, 8),
    (1, 9, 8, 3, 4, 2, 5, 6, 7),
    (8, 5, 9, 7, 6, 1, 4, 2, 3),
    (4, 2, 6, 8, 5, 3, 7, 9, 1),
    (7, 1, 3, 9, 2, 4, 8, 5, 6),
    (9, 6, 1, 5, 3, 7, 2, 8, 4),
    (2, 8, 7, 4, 1, 9, 6, 3, 5),
    (3, 4, 5, 2, 8, 6, 1, 7, 9),
)

PUZZLE = (
    (5, 3, 0, 0, 7, 0, 0, 0, 0),
    (6, 0, 0, 1, 9, 5, 0, 0, 0),
    (0, 9, 8, 0, 0, 0, 0, 6, 0),
    (8, 0, 0, 0, 6, 0, 0, 0, 3),
    (4, 0, 0, 8, 0, 3, 0, 0, 1),
    (7, 0, 0, 0, 2, 0, 0, 0, 6),
    (0, 6, 0, 0, 0, 0, 2, 8, 0),
    (0, 0, 0, 4, 1, 9, 0, 0, 5),
    (0, 0, 0, 0, 8, 0, 0, 7, 9),
)


def _grid_with(cells: dict[tuple[int, int], int]) -> Grid:
    rows = [[0] * 9 for _ in range(9)]
    for (row, col), value in cells.items():
        rows[row][col] = value
    return tuple(tuple(row) for row in rows)


# --- Pure validation logic (no Qt) ---


def test_no_conflicts_in_empty_grid() -> None:
    assert find_conflicts(_grid_with({})) == set()


def test_row_conflict_detected() -> None:
    conflicts = find_conflicts(_grid_with({(0, 0): 5, (0, 4): 5}))
    assert conflicts == {(0, 0), (0, 4)}


def test_column_conflict_detected() -> None:
    conflicts = find_conflicts(_grid_with({(0, 0): 5, (6, 0): 5}))
    assert conflicts == {(0, 0), (6, 0)}


def test_box_conflict_detected() -> None:
    conflicts = find_conflicts(_grid_with({(0, 0): 5, (1, 1): 5}))
    assert conflicts == {(0, 0), (1, 1)}


def test_solved_grid_has_no_conflicts_and_is_complete() -> None:
    assert find_conflicts(SOLVED) == set()
    assert is_complete_and_valid(SOLVED)


def test_incomplete_grid_is_not_complete() -> None:
    almost = _grid_with({(row, col): SOLVED[row][col] for row in range(9) for col in range(9)})
    almost = tuple(
        tuple(0 if (r, c) == (8, 8) else almost[r][c] for c in range(9)) for r in range(9)
    )
    assert not is_complete_and_valid(almost)


def test_solve_grid_returns_valid_solution() -> None:
    assert solve_grid(PUZZLE) == SOLVED


# --- Widget behavior (needs QApplication) ---


def test_board_loads_grid_and_reports_values(qapp: QApplication) -> None:
    board = SudokuBoard()
    board.load_grid(SOLVED)
    assert len(board._cells) == 81
    assert board.current_grid() == SOLVED


def test_fixed_cells_are_read_only(qapp: QApplication) -> None:
    board = SudokuBoard()
    board.load_grid(_grid_with({(0, 0): 5}))
    assert board._cells[(0, 0)].fixed  # given value -> fixed
    assert not board._cells[(0, 1)].fixed  # blank -> editable


def test_pause_disables_cells(qapp: QApplication) -> None:
    board = SudokuBoard()
    board.load_grid(SOLVED)
    board.set_paused(True)
    assert all(not cell.isEnabled() for cell in board._cells.values())
    board.set_paused(False)
    assert all(cell.isEnabled() for cell in board._cells.values())


def test_completion_signal_emitted_when_solved(qapp: QApplication) -> None:
    puzzle = tuple(
        tuple(0 if (r, c) == (0, 0) else SOLVED[r][c] for c in range(9)) for r in range(9)
    )
    board = SudokuBoard()
    board.load_grid(puzzle)
    fired: list[bool] = []
    board.completed.connect(lambda: fired.append(True))
    board._cells[(0, 0)].set_value(5)  # the one correct missing value
    assert fired == [True]


def test_wrong_entry_emits_one_mistake_for_selected_cell(qapp: QApplication) -> None:
    board = SudokuBoard()
    board.load_grid(_grid_with({(0, 1): 5}))
    mistakes: list[bool] = []
    board.mistake_made.connect(lambda: mistakes.append(True))

    board._select_cell(0, 0)
    board.set_selected_value(5)

    assert mistakes == [True]
    assert find_conflicts(board.current_grid()) == {(0, 0), (0, 1)}


def test_erase_and_undo_do_not_emit_new_mistakes(qapp: QApplication) -> None:
    board = SudokuBoard()
    board.load_grid(_grid_with({(0, 1): 5}))
    mistakes: list[bool] = []
    board.mistake_made.connect(lambda: mistakes.append(True))

    board._select_cell(0, 0)
    board.set_selected_value(5)
    board.erase_selected()
    board.undo()

    assert mistakes == [True]


def test_arrow_keys_move_selection_between_cells(qapp: QApplication) -> None:
    board = SudokuBoard()
    board.load_grid(PUZZLE)
    board.show()
    board._select_cell(0, 2)
    board._cells[(0, 2)].setFocus()

    QTest.keyClick(board._cells[(0, 2)], Qt.Key.Key_Right)
    assert board._selected == (0, 3)

    QTest.keyClick(board._cells[(0, 3)], Qt.Key.Key_Down)
    assert board._selected == (1, 3)


def test_correct_entry_removes_matching_notes_from_all_peers(
    qapp: QApplication,
) -> None:
    board = SudokuBoard()
    board.load_grid(PUZZLE)
    peer_cells = ((0, 3), (1, 2), (1, 1))
    for peer in (*peer_cells, (4, 4)):
        board._cells[peer].toggle_note(4)

    board._select_cell(0, 2)
    board.set_selected_value(4)

    assert all(4 not in board._cells[peer].notes() for peer in peer_cells)
    assert board._cells[(4, 4)].notes() == {4}


def test_wrong_entry_keeps_matching_peer_notes(qapp: QApplication) -> None:
    board = SudokuBoard()
    board.load_grid(PUZZLE)
    board._cells[(0, 3)].toggle_note(2)

    board._select_cell(0, 2)
    board.set_selected_value(2)

    assert board._cells[(0, 3)].notes() == {2}


def test_correct_count_uses_solution_not_only_conflict_state(qapp: QApplication) -> None:
    board = SudokuBoard()
    board.load_grid(PUZZLE)

    board._select_cell(0, 2)
    board.set_selected_value(2)
    assert board.correct_editable_count() == 0

    board.set_selected_value(4)
    assert board.correct_editable_count() == 1
