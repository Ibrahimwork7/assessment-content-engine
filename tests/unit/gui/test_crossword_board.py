"""Tests for the Crossword board component."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from assessment_content_engine.domain import CrosswordClue, CrosswordPuzzle, Direction
from assessment_content_engine.gui.components.crossword_board import (
    CrosswordBoard,
    clue_is_solved,
    clue_key,
    filled_answer,
)

CAT = CrosswordClue(1, Direction.ACROSS, "Feline companion", "CAT", 0, 0)
COW = CrosswordClue(2, Direction.DOWN, "Farm animal", "COW", 0, 0)
PUZZLE = CrosswordPuzzle(3, 3, (CAT, COW))


def _load_board() -> CrosswordBoard:
    board = CrosswordBoard()
    board.load_puzzle(PUZZLE)
    return board


def _fill(board: CrosswordBoard, values: dict[tuple[int, int], str]) -> None:
    for (row, col), letter in values.items():
        board._cells[(row, col)].setText(letter)
        board._handle_value_changed(row, col, letter)


def test_filled_answer_and_solved_helpers() -> None:
    values = {(0, 0): "C", (0, 1): "A", (0, 2): "T"}

    assert filled_answer(CAT, values) == "CAT"
    assert clue_is_solved(CAT, values)
    assert not clue_is_solved(COW, values)
    assert clue_key(CAT) == (1, "across")


def test_load_puzzle_renders_active_and_black_cells(qapp: QApplication) -> None:
    board = _load_board()

    assert len(board._cells) == 9
    assert board.size().width() == 222
    assert board.size().height() == 222
    assert all(cell.width() == cell.height() for cell in board._cells.values())
    assert not board._cells[(0, 0)].black
    assert board._cells[(1, 1)].black
    assert board.active_clue is CAT


def test_conflict_cells_detect_wrong_letters(qapp: QApplication) -> None:
    board = _load_board()

    board._cells[(0, 1)].setText("Z")

    assert board.conflict_cells() == {(0, 1)}


def test_correct_grid_waits_for_explicit_submission(qapp: QApplication) -> None:
    board = _load_board()
    events: list[str] = []
    board.completed.connect(lambda: events.append("completed"))

    _fill(board, {(0, 0): "C", (0, 1): "A", (0, 2): "T", (1, 0): "O", (2, 0): "W"})

    assert set(board.completed_clues()) == {(1, "across"), (2, "down")}
    assert board.is_completed()
    assert events == []


def test_select_clue_changes_active_clue(qapp: QApplication) -> None:
    board = _load_board()

    board.select_clue(COW)

    assert board.active_clue is COW
    assert board._selected == (0, 0)


def test_navigation_tab_moves_between_clues(qapp: QApplication) -> None:
    board = _load_board()

    board._handle_navigation(0, 0, int(Qt.Key.Key_Tab))

    assert board.active_clue is COW


def test_pause_disables_active_cells(qapp: QApplication) -> None:
    board = _load_board()

    board.set_paused(True)

    assert not board._cells[(0, 0)].isEnabled()
    assert not board._cells[(0, 1)].isEnabled()
