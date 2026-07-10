"""Complete Sudoku game screen.

Composes the Sudoku board, timer, assessment focus monitoring, and design-system
components into a playable screen. All puzzle loading and completion recording
go through ``PuzzleService`` only.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from assessment_content_engine.core import EngineError
from assessment_content_engine.domain import Difficulty, SudokuPuzzle
from assessment_content_engine.gui.components.buttons import GhostButton, PrimaryButton
from assessment_content_engine.gui.components.cards import PanelCard
from assessment_content_engine.gui.components.dialogs import show_error
from assessment_content_engine.gui.components.layout import ScreenHeader, configure_screen_layout
from assessment_content_engine.gui.components.sudoku_board import SudokuBoard
from assessment_content_engine.gui.components.timer import GameTimer
from assessment_content_engine.gui.services.puzzle_service import PuzzleService
from assessment_content_engine.gui.state.session_state import SessionState

_BOARD_PAGE = 0
_COMPLETED_PAGE = 1
_DEFAULT_MAX_FOCUS_VIOLATIONS = 3


def _format_time(seconds: int) -> str:
    minutes, secs = divmod(seconds, 60)
    return f"{minutes:02d}:{secs:02d}"


def _score(difficulty: Difficulty | None, elapsed_seconds: int, mistakes: int) -> int:
    """Return a simple GUI-only score for the result presentation."""
    difficulty_bonus = {
        Difficulty.EASY: 100,
        Difficulty.MEDIUM: 200,
        Difficulty.HARD: 300,
        Difficulty.EXPERT: 400,
        None: 100,
    }[difficulty]
    time_penalty = elapsed_seconds // 5
    mistake_penalty = mistakes * 25
    return max(0, difficulty_bonus + 1000 - time_penalty - mistake_penalty)


class SudokuView(QWidget):
    """Playable Sudoku screen driven entirely through PuzzleService."""

    def __init__(
        self,
        state: SessionState,
        service: PuzzleService,
        *,
        on_back: Callable[[], None],
        on_return_to_games: Callable[[], None],
        max_focus_violations: int = _DEFAULT_MAX_FOCUS_VIOLATIONS,
    ) -> None:
        super().__init__()
        self._state = state
        self._service = service
        self._on_return_to_games = on_return_to_games
        self._board = SudokuBoard()
        self._timer = GameTimer()
        self._completed = False
        self._notes_enabled = False
        self._mistakes = 0
        self._focus_loss_count = 0
        self._max_focus_violations = max_focus_violations

        application = QApplication.instance()
        if isinstance(application, QApplication):
            application.applicationStateChanged.connect(self._handle_application_state)

        layout = QVBoxLayout(self)
        configure_screen_layout(layout)

        self._header = ScreenHeader("Sudoku", "Assessment mode")

        self._stack = QStackedWidget()
        self._stack.addWidget(self._build_board_page(on_back))
        self._stack.addWidget(self._build_completed_page())

        self._status = QLabel("")
        self._status.setObjectName("Muted")
        self._status.setWordWrap(True)

        layout.addWidget(self._header)
        layout.addWidget(self._stack, 1)
        layout.addWidget(self._status)

        self._board.completed.connect(self._handle_completed)
        self._board.changed.connect(self._handle_changed)

    def refresh(self) -> None:
        """Entry point called by navigation when the Sudoku screen is shown."""
        self._sync_difficulty_selector()
        self._load_puzzle()

    # --- page construction -------------------------------------------------

    def _build_board_page(self, on_back: Callable[[], None]) -> QWidget:
        page = QWidget()
        page_layout = QHBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(26)

        board_panel = PanelCard()
        board_layout = QVBoxLayout(board_panel)
        board_layout.setContentsMargins(28, 28, 28, 28)
        board_layout.addWidget(self._board, alignment=Qt.AlignmentFlag.AlignCenter)

        side_panel = PanelCard()
        side_panel.setMaximumWidth(360)
        side_layout = QVBoxLayout(side_panel)
        side_layout.setContentsMargins(24, 24, 24, 24)
        side_layout.setSpacing(14)

        self._difficulty_selector = QComboBox()
        for difficulty in Difficulty:
            self._difficulty_selector.addItem(difficulty.value.title(), difficulty.value)
        self._difficulty_selector.currentIndexChanged.connect(self._change_difficulty)

        self._mistake_label = QLabel("Mistakes: 0")
        self._mistake_label.setObjectName("SectionTitle")
        self._focus_label = QLabel("Focus warnings: 0")
        self._focus_label.setObjectName("Muted")
        self._focus_label.setWordWrap(True)

        side_layout.addWidget(self._timer)
        side_layout.addWidget(QLabel("Difficulty"))
        side_layout.addWidget(self._difficulty_selector)
        side_layout.addWidget(self._mistake_label)
        side_layout.addWidget(self._focus_label)
        side_layout.addSpacing(6)
        side_layout.addLayout(self._utility_controls(on_back))
        side_layout.addSpacing(8)
        side_layout.addLayout(self._number_keypad())
        side_layout.addStretch(1)

        page_layout.addWidget(board_panel, 1)
        page_layout.addWidget(side_panel)
        return page

    def _build_completed_page(self) -> QWidget:
        page = PanelCard()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(28, 40, 28, 40)
        page_layout.setSpacing(14)
        heading = QLabel("Assessment Complete")
        heading.setObjectName("ScreenTitle")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._result_summary = QLabel("")
        self._result_summary.setObjectName("Muted")
        self._result_summary.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._result_summary.setWordWrap(True)

        play_again = PrimaryButton("New Game")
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

    def _utility_controls(self, on_back: Callable[[], None]) -> QGridLayout:
        controls = QGridLayout()
        controls.setSpacing(8)

        undo = GhostButton("Undo")
        undo.clicked.connect(self._undo)
        eraser = GhostButton("Eraser")
        eraser.clicked.connect(self._erase)
        self._notes = GhostButton("Notes")
        self._notes.setCheckable(True)
        self._notes.clicked.connect(self._toggle_notes)
        hint = GhostButton("Hint")
        hint.clicked.connect(self._hint)
        new_game = PrimaryButton("New Game")
        new_game.clicked.connect(self._load_puzzle)
        back = GhostButton("Back")
        back.clicked.connect(on_back)

        controls.addWidget(undo, 0, 0)
        controls.addWidget(eraser, 0, 1)
        controls.addWidget(self._notes, 1, 0)
        controls.addWidget(hint, 1, 1)
        controls.addWidget(new_game, 2, 0, 1, 2)
        controls.addWidget(back, 3, 0, 1, 2)
        return controls

    def _number_keypad(self) -> QGridLayout:
        keypad = QGridLayout()
        keypad.setSpacing(10)
        for number in range(1, 10):
            button = PrimaryButton(str(number))
            button.setMinimumWidth(74)
            button.setMinimumHeight(58)
            button.clicked.connect(lambda _checked=False, value=number: self._enter_number(value))
            keypad.addWidget(button, (number - 1) // 3, (number - 1) % 3)
        return keypad

    # --- lifecycle ---------------------------------------------------------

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
        self._mistakes = 0
        self._focus_loss_count = 0
        self._notes_enabled = False
        self._notes.setChecked(False)

        self._board.load_grid(content.grid)
        self._stack.setCurrentIndex(_BOARD_PAGE)
        self._status.setText("Fill every cell. The timer keeps running during assessment.")
        self._update_counters()
        self._timer.start()

    # --- interaction -------------------------------------------------------

    def _change_difficulty(self) -> None:
        selected = self._difficulty_selector.currentData()
        if not isinstance(selected, str):
            return
        self._state.selected_difficulty = Difficulty(selected)
        self._load_puzzle()

    def _sync_difficulty_selector(self) -> None:
        if self._state.selected_difficulty is None:
            return
        target = self._state.selected_difficulty.value
        index = self._difficulty_selector.findData(target)
        if index >= 0:
            self._difficulty_selector.blockSignals(True)
            self._difficulty_selector.setCurrentIndex(index)
            self._difficulty_selector.blockSignals(False)

    def _enter_number(self, value: int) -> None:
        if self._completed:
            return
        if self._notes_enabled:
            self._status.setText(f"Note mode active. Candidate noted: {value}.")
            return
        self._board.set_selected_value(value)

    def _undo(self) -> None:
        if not self._board.undo():
            self._status.setText("Nothing to undo.")

    def _erase(self) -> None:
        self._board.erase_selected()

    def _toggle_notes(self) -> None:
        self._notes_enabled = self._notes.isChecked()
        self._status.setText("Notes enabled." if self._notes_enabled else "Notes disabled.")

    def _hint(self) -> None:
        candidates = sorted(self._board.candidates_for_selected())
        if candidates:
            self._status.setText("Possible values: " + ", ".join(str(v) for v in candidates))
        else:
            self._status.setText("Select an empty editable cell for a hint.")

    def _handle_changed(self, conflicts: int) -> None:
        if self._completed:
            return
        self._mistakes = conflicts
        self._update_counters()
        if conflicts:
            self._status.setText(f"{conflicts} conflicting cell(s) highlighted.")
        else:
            self._status.setText("No conflicts.")

    def _handle_application_state(self, state: Qt.ApplicationState) -> None:
        if state is Qt.ApplicationState.ApplicationActive:
            return
        self._record_focus_loss()

    def _record_focus_loss(self) -> None:
        if self._completed or self._state.current_puzzle is None:
            return
        self._focus_loss_count += 1
        self._update_counters()
        if self._focus_loss_count >= self._max_focus_violations:
            self._end_for_focus_violations()
        else:
            self._status.setText(
                "Warning: focus left the assessment window. The timer is still running."
            )

    def _end_for_focus_violations(self) -> None:
        self._completed = True
        self._timer.stop()
        self._board.set_paused(True)
        self._state.elapsed_seconds = self._timer.elapsed_seconds
        self._result_summary.setText(
            "Assessment ended due to focus warnings.\n"
            f"Warnings: {self._focus_loss_count}\n"
            f"Time: {_format_time(self._state.elapsed_seconds)}"
        )
        self._stack.setCurrentIndex(_COMPLETED_PAGE)

    def _handle_completed(self) -> None:
        if self._completed:
            return
        self._completed = True
        self._timer.stop()
        self._state.elapsed_seconds = self._timer.elapsed_seconds
        self._state.completed = True

        difficulty = self._state.selected_difficulty
        elapsed = self._state.elapsed_seconds
        self._result_summary.setText(
            f"Difficulty: {difficulty.value.title() if difficulty is not None else 'Unknown'}\n"
            f"Time: {_format_time(elapsed)}\n"
            f"Mistakes: {self._mistakes}\n"
            f"Focus warnings: {self._focus_loss_count}\n"
            f"Score: {_score(difficulty, elapsed, self._mistakes)}"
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

    def _update_counters(self) -> None:
        self._mistake_label.setText(f"Mistakes: {self._mistakes}")
        self._focus_label.setText(
            f"Focus warnings: {self._focus_loss_count}/{self._max_focus_violations}"
        )
