"""Complete Sudoku game screen.

Composes the existing Sudoku board, timer, and design-system components into a
playable screen. All puzzle loading and completion recording go through
``PuzzleService`` — this view holds no backend, dataset, or generation logic.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from assessment_content_engine.core import EngineError
from assessment_content_engine.domain import SudokuPuzzle
from assessment_content_engine.gui.components.buttons import GhostButton, PrimaryButton
from assessment_content_engine.gui.components.cards import PanelCard
from assessment_content_engine.gui.components.dialogs import show_error
from assessment_content_engine.gui.components.layout import ScreenHeader, configure_screen_layout
from assessment_content_engine.gui.components.sudoku_board import SudokuBoard
from assessment_content_engine.gui.components.timer import GameTimer
from assessment_content_engine.gui.services.puzzle_service import PuzzleService
from assessment_content_engine.gui.state.session_state import SessionState

_BOARD_PAGE = 0
_PAUSED_PAGE = 1
_COMPLETED_PAGE = 2


def _format_time(seconds: int) -> str:
    minutes, secs = divmod(seconds, 60)
    return f"{minutes:02d}:{secs:02d}"


class SudokuView(QWidget):
    """Playable Sudoku screen driven entirely through PuzzleService."""

    def __init__(
        self,
        state: SessionState,
        service: PuzzleService,
        *,
        on_back: Callable[[], None],
        on_return_to_games: Callable[[], None],
    ) -> None:
        super().__init__()
        self._state = state
        self._service = service
        self._on_return_to_games = on_return_to_games
        self._board = SudokuBoard()
        self._timer = GameTimer()
        self._paused = False
        self._completed = False

        layout = QVBoxLayout(self)
        configure_screen_layout(layout)

        self._header = ScreenHeader("Sudoku", "Loading puzzle...")

        self._pause_button = GhostButton("Pause")
        self._pause_button.clicked.connect(self._toggle_pause)
        new_button = GhostButton("New Puzzle")
        new_button.clicked.connect(self._load_puzzle)
        back_button = GhostButton("Back")
        back_button.clicked.connect(on_back)

        controls = QHBoxLayout()
        controls.setSpacing(14)
        controls.addWidget(self._timer)
        controls.addStretch(1)
        controls.addWidget(self._pause_button)
        controls.addWidget(new_button)
        controls.addWidget(back_button)

        self._stack = QStackedWidget()
        self._stack.addWidget(self._build_board_page())
        self._stack.addWidget(self._build_paused_page())
        self._stack.addWidget(self._build_completed_page())

        self._status = QLabel("")
        self._status.setObjectName("Muted")
        self._status.setWordWrap(True)

        layout.addWidget(self._header)
        layout.addLayout(controls)
        layout.addWidget(self._stack, 1)
        layout.addWidget(self._status)

        self._board.completed.connect(self._handle_completed)
        self._board.changed.connect(self._handle_changed)

    # --- page construction -------------------------------------------------

    def _build_board_page(self) -> QWidget:
        page = PanelCard()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(28, 26, 28, 26)
        page_layout.addWidget(self._board, alignment=Qt.AlignmentFlag.AlignCenter)
        return page

    def _build_paused_page(self) -> QWidget:
        page = PanelCard()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(28, 40, 28, 40)
        page_layout.setSpacing(18)
        title = QLabel("Paused")
        title.setObjectName("ScreenTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint = QLabel("The board is hidden and input is disabled while paused.")
        hint.setObjectName("Muted")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        resume = PrimaryButton("Resume")
        resume.clicked.connect(self._toggle_pause)
        page_layout.addStretch(1)
        page_layout.addWidget(title)
        page_layout.addWidget(hint)
        page_layout.addWidget(resume, alignment=Qt.AlignmentFlag.AlignCenter)
        page_layout.addStretch(1)
        return page

    def _build_completed_page(self) -> QWidget:
        page = PanelCard()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(28, 40, 28, 40)
        page_layout.setSpacing(14)
        heading = QLabel("Puzzle Solved")
        heading.setObjectName("ScreenTitle")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._result_summary = QLabel("")
        self._result_summary.setObjectName("Muted")
        self._result_summary.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._result_summary.setWordWrap(True)

        play_again = PrimaryButton("Play Again")
        play_again.clicked.connect(self._load_puzzle)
        return_to_games = GhostButton("Return to Games")
        return_to_games.clicked.connect(self._on_return_to_games)

        actions = QHBoxLayout()
        actions.setSpacing(14)
        actions.addStretch(1)
        actions.addWidget(play_again)
        actions.addWidget(return_to_games)
        actions.addStretch(1)

        page_layout.addStretch(1)
        page_layout.addWidget(heading)
        page_layout.addWidget(self._result_summary)
        page_layout.addLayout(actions)
        page_layout.addStretch(1)
        return page

    # --- lifecycle ---------------------------------------------------------

    def refresh(self) -> None:
        """Entry point called by navigation when the Sudoku screen is shown."""
        self._load_puzzle()

    def _load_puzzle(self) -> None:
        if self._state.selected_game is None or self._state.selected_difficulty is None:
            self._status.setText("Select a game and difficulty first.")
            return

        difficulty = self._state.selected_difficulty
        self._header.set_subtitle(f"Difficulty: {difficulty.value.title()}")
        try:
            puzzle = self._service.next_puzzle(
                self._state.selected_game,
                difficulty,
                self._state.user_id,
            )
        except EngineError as exc:
            self._state.last_error = str(exc)
            self._status.setText("Puzzle could not be loaded.")
            show_error(self, "Sudoku Error", str(exc))
            return

        content = puzzle.content
        if not isinstance(content, SudokuPuzzle):
            self._status.setText("Loaded puzzle is not a Sudoku puzzle.")
            return

        self._state.current_puzzle = puzzle
        self._state.elapsed_seconds = 0
        self._state.completed = False
        self._state.last_error = None
        self._completed = False
        self._paused = False

        self._board.load_grid(content.grid)
        self._pause_button.setText("Pause")
        self._pause_button.setEnabled(True)
        self._stack.setCurrentIndex(_BOARD_PAGE)
        self._status.setText("Fill every cell. Numbers may not repeat in a row, column, or box.")
        self._timer.start()

    # --- interaction -------------------------------------------------------

    def _toggle_pause(self) -> None:
        if self._completed:
            return
        self._paused = not self._paused
        self._board.set_paused(self._paused)
        if self._paused:
            self._timer.pause()
            self._pause_button.setText("Resume")
            self._stack.setCurrentIndex(_PAUSED_PAGE)
        else:
            self._timer.resume()
            self._pause_button.setText("Pause")
            self._stack.setCurrentIndex(_BOARD_PAGE)

    def _handle_changed(self, conflicts: int) -> None:
        if self._completed:
            return
        if conflicts:
            self._status.setText(f"{conflicts} cell(s) in conflict.")
        else:
            self._status.setText("No conflicts.")

    def _handle_completed(self) -> None:
        if self._completed:
            return
        self._completed = True
        self._timer.stop()
        self._state.elapsed_seconds = self._timer.elapsed_seconds
        self._state.completed = True
        self._pause_button.setEnabled(False)

        difficulty = (
            self._state.selected_difficulty.value.title()
            if self._state.selected_difficulty is not None
            else "Unknown"
        )
        elapsed = self._state.elapsed_seconds
        self._result_summary.setText(
            f"Difficulty: {difficulty}\n"
            f"Time: {_format_time(elapsed)}\n"
            f"Result: Solved"
        )
        self._stack.setCurrentIndex(_COMPLETED_PAGE)

        puzzle = self._state.current_puzzle
        if puzzle is None:
            return
        try:
            self._service.complete(
                self._state.user_id,
                puzzle.puzzle_id,
                elapsed_seconds=elapsed,
            )
        except EngineError as exc:
            self._state.last_error = str(exc)
            show_error(self, "Sudoku Error", str(exc))
