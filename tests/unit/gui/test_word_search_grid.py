"""Tests for the Word Search grid component (geometry logic and widget behavior)."""

from __future__ import annotations

from PySide6.QtWidgets import QApplication

from assessment_content_engine.gui.components.word_search_grid import (
    WordSearchGrid,
    line_between,
)

GRID = (
    ("C", "A", "T"),
    ("O", "X", "X"),
    ("W", "X", "X"),
)


# --- Pure geometry logic (no Qt) ---


def test_line_horizontal() -> None:
    assert line_between((0, 0), (0, 2)) == [(0, 0), (0, 1), (0, 2)]


def test_line_vertical() -> None:
    assert line_between((0, 0), (2, 0)) == [(0, 0), (1, 0), (2, 0)]


def test_line_diagonal() -> None:
    assert line_between((0, 0), (2, 2)) == [(0, 0), (1, 1), (2, 2)]


def test_line_reversed() -> None:
    assert line_between((0, 2), (0, 0)) == [(0, 2), (0, 1), (0, 0)]


def test_line_invalid_shape_collapses_to_anchor() -> None:
    assert line_between((0, 0), (1, 2)) == [(0, 0)]  # not a straight line


def test_line_single_cell() -> None:
    assert line_between((1, 1), (1, 1)) == [(1, 1)]


# --- Widget behavior (needs QApplication) ---


def test_grid_loads_cells(qapp: QApplication) -> None:
    grid = WordSearchGrid()
    grid.load_grid(GRID)
    assert len(grid._cells) == 9
    assert grid._cells[(0, 0)].text() == "C"


def test_grid_scales_cells_to_board_dimension(qapp: QApplication) -> None:
    grid = WordSearchGrid()
    easy_grid = tuple(tuple("A" for _ in range(10)) for _ in range(10))
    expert_grid = tuple(tuple("A" for _ in range(18)) for _ in range(18))

    grid.load_grid(easy_grid)
    easy_size = grid._cells[(0, 0)].width()
    grid.load_grid(expert_grid)
    expert_size = grid._cells[(0, 0)].width()

    assert easy_size == 56
    assert expert_size < easy_size
    assert expert_size >= 34


def test_mark_found_sets_found_state(qapp: QApplication) -> None:
    grid = WordSearchGrid()
    grid.load_grid(GRID)
    grid.mark_found([(0, 0), (0, 1), (0, 2)])
    assert grid._cells[(0, 0)]._found
    assert not grid._cells[(1, 1)]._found


def test_set_paused_blocks_selection(qapp: QApplication) -> None:
    grid = WordSearchGrid()
    grid.load_grid(GRID)
    grid.set_paused(True)
    assert grid._paused
