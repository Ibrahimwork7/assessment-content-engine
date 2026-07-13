"""Complete Sudoku game screen.

Composes the Sudoku board, timer, assessment controller, and design-system
components into a playable screen. All puzzle loading and completion recording
go through ``PuzzleService`` only.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from assessment_content_engine.core import EngineError
from assessment_content_engine.domain import Difficulty, SudokuPuzzle
from assessment_content_engine.gui.assessment import (
    AssessmentController,
    AssessmentSnapshot,
    JsonValue,
    TerminationReason,
)
from assessment_content_engine.gui.components.buttons import GhostButton, PrimaryButton
from assessment_content_engine.gui.components.dialogs import show_error
from assessment_content_engine.gui.components.layout import configure_screen_layout
from assessment_content_engine.gui.components.sudoku_board import (
    SudokuBoard,
    find_conflicts,
    is_complete_and_valid,
)
from assessment_content_engine.gui.components.timer import GameTimer
from assessment_content_engine.gui.scoring import (
    ScoreMetrics,
    build_result,
    calculate_score,
)
from assessment_content_engine.gui.services.puzzle_service import PuzzleService
from assessment_content_engine.gui.state.session_state import SessionState
from assessment_content_engine.puzzle_engine import Game

_BOARD_PAGE = 0
_COMPLETED_PAGE = 1
_MAX_MISTAKES = 3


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
        on_home: Callable[[], None] | None = None,
        on_new_game: Callable[[], None] | None = None,
        assessment: AssessmentController | None = None,
    ) -> None:
        super().__init__()
        self.setObjectName("SudokuScreen")
        self._state = state
        self._service = service
        self._on_return_to_games = on_return_to_games
        self._on_back = on_back
        self._on_home = on_home or on_back
        self._on_new_game = on_new_game or on_back
        self._board = SudokuBoard()
        self._timer = GameTimer()
        self._completed = False
        self._notes_enabled = False
        self._mistakes = 0
        self._assessment = assessment
        self._difficulty_buttons: dict[Difficulty, GhostButton] = {}

        layout = QVBoxLayout(self)
        configure_screen_layout(layout)
        layout.setContentsMargins(36, 26, 36, 28)

        self._stack = QStackedWidget()
        self._stack.addWidget(self._build_board_page(on_back))
        self._stack.addWidget(self._build_completed_page())

        self._status = QLabel("")
        self._status.setObjectName("Muted")
        self._status.setWordWrap(True)

        layout.addWidget(self._stack, 1)
        layout.addWidget(self._status)

        self._board.completed.connect(self._handle_completed)
        self._board.changed.connect(self._handle_changed)
        self._board.mistake_made.connect(self._handle_mistake)

    def refresh(self) -> None:
        """Entry point called by navigation when the Sudoku screen is shown."""
        self._sync_difficulty_selector()
        self._load_puzzle()

    # --- page construction -------------------------------------------------

    def _build_board_page(self, on_back: Callable[[], None]) -> QWidget:
        page = QWidget()
        page_layout = QHBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(32)

        board_column = QWidget()
        board_column.setObjectName("SudokuBoardColumn")
        board_layout = QVBoxLayout(board_column)
        board_layout.setContentsMargins(0, 0, 0, 0)
        board_layout.setSpacing(18)
        board_layout.addWidget(self._difficulty_bar())
        board_layout.addStretch(1)
        board_layout.addWidget(self._board, alignment=Qt.AlignmentFlag.AlignCenter)
        board_layout.addStretch(1)

        side_panel = QWidget()
        side_panel.setObjectName("SudokuSidePanel")
        side_panel.setMinimumWidth(300)
        side_panel.setMaximumWidth(380)
        side_layout = QVBoxLayout(side_panel)
        side_layout.setContentsMargins(4, 0, 4, 0)
        side_layout.setSpacing(18)

        self._mistake_label = QLabel("Mistakes: 0")
        self._mistake_label.setObjectName("SectionTitle")
        self._timer_label = QLabel("Time")
        self._timer_label.setObjectName("Muted")
        self._timer_label.setAlignment(Qt.AlignmentFlag.AlignRight)

        top_stats = QHBoxLayout()
        top_stats.setSpacing(18)
        mistakes = QVBoxLayout()
        mistakes.setSpacing(2)
        mistake_title = QLabel("Mistakes")
        mistake_title.setObjectName("Muted")
        mistakes.addWidget(mistake_title)
        mistakes.addWidget(self._mistake_label)
        time_box = QVBoxLayout()
        time_box.setSpacing(2)
        time_box.addWidget(self._timer_label)
        time_box.addWidget(self._timer)
        top_stats.addLayout(mistakes)
        top_stats.addStretch(1)
        top_stats.addLayout(time_box)

        side_layout.addLayout(top_stats)
        side_layout.addLayout(self._utility_controls())
        side_layout.addLayout(self._number_keypad())
        finish = PrimaryButton("Finish Assessment")
        finish.setObjectName("SudokuNewGameButton")
        finish.clicked.connect(self._finish_early)
        side_layout.addWidget(finish)
        navigation = QHBoxLayout()
        navigation.setSpacing(8)
        new_game = GhostButton("New Game")
        new_game.clicked.connect(lambda: self._leave(self._on_new_game))
        games = GhostButton("Games")
        games.clicked.connect(lambda: self._leave(self._on_return_to_games))
        home = GhostButton("Home")
        home.clicked.connect(lambda: self._leave(self._on_home))
        navigation.addWidget(new_game)
        navigation.addWidget(games)
        navigation.addWidget(home)
        side_layout.addLayout(navigation)
        side_layout.addStretch(1)

        page_layout.addWidget(board_column, 65)
        page_layout.addWidget(side_panel, 35)
        return page

    def _build_completed_page(self) -> QWidget:
        page = QWidget()
        page.setObjectName("SudokuResultPanel")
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
        play_again.clicked.connect(self._on_new_game)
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

    def _difficulty_bar(self) -> QWidget:
        bar = QWidget()
        bar.setObjectName("SudokuDifficultyBar")
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        label = QLabel("Difficulty:")
        label.setObjectName("SudokuDifficultyLabel")
        layout.addWidget(label)
        for difficulty in Difficulty:
            button = GhostButton(difficulty.value.title())
            button.setObjectName("SudokuDifficultyButton")
            button.clicked.connect(
                lambda _checked=False, value=difficulty: self._change_difficulty(value)
            )
            self._difficulty_buttons[difficulty] = button
            layout.addWidget(button)
        layout.addStretch(1)
        return bar

    def _utility_controls(self) -> QGridLayout:
        controls = QGridLayout()
        controls.setSpacing(14)

        undo = GhostButton("Undo")
        undo.setObjectName("SudokuToolButton")
        undo.clicked.connect(self._undo)
        eraser = GhostButton("Eraser")
        eraser.setObjectName("SudokuToolButton")
        eraser.clicked.connect(self._erase)
        self._notes = GhostButton("Notes")
        self._notes.setObjectName("SudokuToolButton")
        self._notes.setCheckable(True)
        self._notes.clicked.connect(self._toggle_notes)
        back = GhostButton("Back")
        back.clicked.connect(lambda: self._leave(self._on_back))

        controls.addWidget(undo, 0, 0)
        controls.addWidget(eraser, 0, 1)
        controls.addWidget(self._notes, 1, 0)
        controls.addWidget(back, 1, 1)
        return controls

    def _number_keypad(self) -> QGridLayout:
        keypad = QGridLayout()
        keypad.setSpacing(8)
        for number in range(1, 10):
            button = PrimaryButton(str(number))
            button.setObjectName("SudokuNumberButton")
            button.clicked.connect(lambda _checked=False, value=number: self._enter_number(value))
            keypad.addWidget(button, (number - 1) // 3, (number - 1) % 3)
        return keypad

    # --- lifecycle ---------------------------------------------------------

    def _load_puzzle(self) -> None:
        if self._state.selected_game is None or self._state.selected_difficulty is None:
            self._status.setText("Select a game and difficulty first.")
            return

        difficulty = self._state.selected_difficulty
        self._refresh_difficulty_buttons()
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
        self._notes_enabled = False
        self._notes.setChecked(False)

        self._board.load_grid(content.grid)
        self._board.set_notes_mode(False)
        self._stack.setCurrentIndex(_BOARD_PAGE)
        self._status.setText("Fill every cell. The timer keeps running during assessment.")
        self._update_counters()
        self._timer.start()
        if self._assessment is not None:
            self._assessment.start_session(
                self._assessment_snapshot,
                self._handle_assessment_terminated,
            )

    # --- interaction -------------------------------------------------------

    def _change_difficulty(self, difficulty: Difficulty) -> None:
        if difficulty is self._state.selected_difficulty:
            return
        self._leave(lambda: self._continue_with_difficulty(difficulty))

    def _continue_with_difficulty(self, difficulty: Difficulty) -> None:
        self._state.selected_difficulty = difficulty
        self._on_new_game()

    def _sync_difficulty_selector(self) -> None:
        self._refresh_difficulty_buttons()

    def _refresh_difficulty_buttons(self) -> None:
        for difficulty, button in self._difficulty_buttons.items():
            active = difficulty is self._state.selected_difficulty
            button.setProperty("activeDifficulty", active)
            style = button.style()
            style.unpolish(button)
            style.polish(button)

    def _enter_number(self, value: int) -> None:
        if self._completed:
            return
        if self._notes_enabled:
            self._board.toggle_note_on_selected(value)
            self._record_assessment_progress()
            return
        self._board.set_selected_value(value)

    def _undo(self) -> None:
        if not self._board.undo():
            self._status.setText("Nothing to undo.")
        self._record_assessment_progress()

    def _erase(self) -> None:
        self._board.erase_selected()
        self._record_assessment_progress()

    def _toggle_notes(self) -> None:
        self._notes_enabled = self._notes.isChecked()
        self._board.set_notes_mode(self._notes_enabled)
        self._status.setText(
            "Notes on: number buttons add pencil marks."
            if self._notes_enabled
            else "Notes off: number buttons enter answers."
        )
        self._record_assessment_progress()

    def _handle_changed(self, conflicts: int) -> None:
        if self._completed:
            return
        self._update_counters()
        if conflicts:
            self._status.setText(f"{conflicts} conflicting cell(s) highlighted.")
        else:
            self._status.setText("No conflicts.")
        self._record_assessment_progress()

    def _handle_mistake(self) -> None:
        if self._completed:
            return
        self._mistakes += 1
        self._update_counters()
        self._record_assessment_progress()
        if self._mistakes >= _MAX_MISTAKES:
            self._end_for_mistakes()
            return
        self._status.setText(
            f"Mistake {self._mistakes}/{_MAX_MISTAKES}. Conflicting entry highlighted."
        )

    def _handle_assessment_terminated(
        self,
        reason: TerminationReason,
        snapshot: AssessmentSnapshot,
    ) -> None:
        self._completed = True
        self._timer.stop()
        self._board.set_paused(True)
        self._state.elapsed_seconds = snapshot.elapsed_seconds
        self._state.completed = False
        self._state.last_error = f"Assessment ended: {reason.value}"
        self._result_summary.setText(
            "Assessment ended and responses were saved.\n"
            f"Reason: {reason.value}\n"
            f"Time: {_format_time(snapshot.elapsed_seconds)}\n"
            f"Completion: {snapshot.completion_percent:.0f}%\n"
            f"Score: {snapshot.score} / 10"
        )
        self._stack.setCurrentIndex(_COMPLETED_PAGE)

    def _end_for_mistakes(self) -> None:
        self._finish_assessment(
            completed=False,
            reason="Assessment ended due to mistakes",
        )

    def _handle_completed(self) -> None:
        self._finish_assessment(completed=True, reason="Completed")

    def _finish_early(self) -> None:
        self._finish_assessment(completed=False, reason="Finished early")

    def _leave(self, destination: Callable[[], None]) -> None:
        self._finish_assessment(
            completed=False,
            reason="Left game",
            destination=destination,
        )

    def _finish_assessment(
        self,
        *,
        completed: bool,
        reason: str,
        destination: Callable[[], None] | None = None,
    ) -> None:
        if self._completed:
            return
        self._completed = True
        self._timer.stop()
        self._board.set_paused(True)
        self._state.elapsed_seconds = self._timer.elapsed_seconds
        self._state.completed = completed
        self._state.last_error = None

        difficulty = self._state.selected_difficulty
        if difficulty is None:
            return
        elapsed = self._state.elapsed_seconds
        result = build_result(self._score_metrics(completed=completed), difficulty, reason=reason)
        self._result_summary.setText(
            f"{reason}\n"
            f"Difficulty: {difficulty.value.title()}\n"
            f"Time: {_format_time(elapsed)}\n"
            f"Mistakes: {self._mistakes}\n"
            f"Completion: {result.completion_percent:.0f}%\n"
            f"Score: {result.score} / 10"
        )
        self._stack.setCurrentIndex(_COMPLETED_PAGE)

        puzzle = self._state.current_puzzle
        if puzzle is not None:
            try:
                self._service.complete(
                    self._state.user_id,
                    puzzle.puzzle_id,
                    elapsed_seconds=elapsed,
                )
            except EngineError as exc:
                self._state.last_error = str(exc)
                show_error(self, "Sudoku Error", str(exc))
        if self._assessment is not None:
            self._assessment.end_session()
        if destination is not None:
            destination()

    def _record_assessment_progress(self) -> None:
        if self._assessment is not None:
            self._assessment.record_progress()

    def _assessment_snapshot(self) -> AssessmentSnapshot:
        puzzle = self._state.current_puzzle
        difficulty = self._state.selected_difficulty
        game = self._state.selected_game
        if puzzle is None or difficulty is None or game is None:
            raise RuntimeError("Sudoku assessment state is incomplete")
        grid = self._board.current_grid()
        grid_payload: list[JsonValue] = []
        for row in grid:
            row_payload: list[JsonValue] = []
            for value in row:
                row_payload.append(value)
            grid_payload.append(row_payload)
        notes_payload: list[JsonValue] = []
        for notes_row in self._board.notes_grid():
            notes_row_payload: list[JsonValue] = []
            for notes in notes_row:
                note_payload: list[JsonValue] = []
                for value in notes:
                    note_payload.append(value)
                notes_row_payload.append(note_payload)
            notes_payload.append(notes_row_payload)
        metrics = self._score_metrics(completed=is_complete_and_valid(grid))
        return AssessmentSnapshot(
            user_id=self._state.user_id,
            game=game,
            puzzle_id=puzzle.puzzle_id,
            difficulty=difficulty,
            elapsed_seconds=self._timer.elapsed_seconds,
            entered_answers={"grid": grid_payload, "notes": notes_payload},
            score=calculate_score(metrics),
            completion_percent=metrics.completion_percent,
            mistakes=self._mistakes,
        )

    def _score_metrics(self, *, completed: bool) -> ScoreMetrics:
        puzzle = self._state.current_puzzle
        if puzzle is None or not isinstance(puzzle.content, SudokuPuzzle):
            raise RuntimeError("Sudoku scoring requires a loaded puzzle")
        initial = puzzle.content.grid
        current = self._board.current_grid()
        conflicts = find_conflicts(current)
        editable = [
            (row, col)
            for row in range(9)
            for col in range(9)
            if initial[row][col] == 0
        ]
        filled = sum(current[row][col] != 0 for row, col in editable)
        correct = sum(
            current[row][col] != 0 and (row, col) not in conflicts
            for row, col in editable
        )
        total = len(editable)
        completion_percent = (filled / total) * 100 if total else 100.0
        return ScoreMetrics(
            game=Game.SUDOKU,
            correct_items=correct,
            total_items=total,
            completion_percent=completion_percent,
            elapsed_seconds=self._timer.elapsed_seconds,
            mistakes=self._mistakes,
            completed=completed,
        )

    def _update_counters(self) -> None:
        self._mistake_label.setText(f"Mistakes: {self._mistakes}/{_MAX_MISTAKES}")
