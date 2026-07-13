"""Tests for crossword clue-number rendering on the board."""

from __future__ import annotations

from PySide6.QtWidgets import QApplication

from assessment_content_engine.domain import CrosswordClue, CrosswordPuzzle, Direction
from assessment_content_engine.gui.components.crossword_board import CrosswordBoard

CAT = CrosswordClue(1, Direction.ACROSS, "Feline companion", "CAT", 0, 0)
COW = CrosswordClue(2, Direction.DOWN, "Farm animal", "COW", 0, 0)
PUZZLE = CrosswordPuzzle(3, 3, (CAT, COW))


def test_starting_cells_get_clue_numbers(qapp: QApplication) -> None:
    board = CrosswordBoard()
    board.load_puzzle(PUZZLE)
    # (0, 0) starts both clues -> numbered; (0, 2) is a letter cell but not a start.
    assert board._cells[(0, 0)].number == 1
    assert board._cells[(0, 2)].number is None
