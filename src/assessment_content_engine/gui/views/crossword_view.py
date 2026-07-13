"""Complete Crossword game screen."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from assessment_content_engine.core import EngineError
from assessment_content_engine.domain import CrosswordClue, CrosswordPuzzle, Direction
from assessment_content_engine.gui.assessment import (
    AssessmentController,
    AssessmentSnapshot,
    JsonValue,
    TerminationReason,
)
from assessment_content_engine.gui.components.buttons import GhostButton, PrimaryButton
from assessment_content_engine.gui.components.cards import PanelCard
from assessment_content_engine.gui.components.crossword_board import (
    ClueKey,
    CrosswordBoard,
    clue_key,
)
from assessment_content_engine.gui.components.dialogs import show_error
from assessment_content_engine.gui.components.layout import ScreenHeader, configure_screen_layout
from assessment_content_engine.gui.components.timer import GameTimer
from assessment_content_engine.gui.scoring import (
    AssessmentResult,
    ScoreMetrics,
    build_result,
    calculate_score,
)
from assessment_content_engine.gui.services.puzzle_service import PuzzleService
from assessment_content_engine.gui.state.session_state import SessionState
from assessment_content_engine.puzzle_engine import Game

_PLAY_PAGE = 0


class _ClueLabel(QLabel):
    """Clickable clue label used by the Crossword view."""

    clicked = Signal(object)

    def __init__(self, clue: CrosswordClue) -> None:
        super().__init__(format_clue(clue))
        self.clue = clue
        self.setObjectName("CrosswordClue")
        self.setWordWrap(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setProperty("activeClue", False)
        self.setProperty("completedClue", False)

    def set_state(self, *, active: bool, completed: bool) -> None:
        """Update active/completed visual state."""
        self.setProperty("activeClue", active)
        self.setProperty("completedClue", completed)
        style = self.style()
        style.unpolish(self)
        style.polish(self)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        super().mousePressEvent(event)
        self.clicked.emit(self.clue)


def split_clues(
    clues: tuple[CrosswordClue, ...],
) -> tuple[list[CrosswordClue], list[CrosswordClue]]:
    """Return clues grouped into Across and Down lists."""
    across = [clue for clue in clues if clue.direction is Direction.ACROSS]
    down = [clue for clue in clues if clue.direction is Direction.DOWN]
    return across, down


def format_clue(clue: CrosswordClue) -> str:
    """Return display text for a crossword clue."""
    return f"{clue.number}. {clue.text} ({clue.length})"


class CrosswordView(QWidget):
    """Playable Crossword screen driven entirely through PuzzleService."""

    def __init__(
        self,
        state: SessionState,
        service: PuzzleService,
        *,
        on_back: Callable[[], None],
        on_complete: Callable[[AssessmentResult], None],
        on_home: Callable[[], None] | None = None,
        on_new_game: Callable[[], None] | None = None,
        on_select_game: Callable[[], None] | None = None,
        assessment: AssessmentController | None = None,
    ) -> None:
        super().__init__()
        self._state = state
        self._service = service
        self._on_complete = on_complete
        self._on_back = on_back
        self._on_home = on_home or on_back
        self._on_new_game = on_new_game or on_back
        self._on_select_game = on_select_game or on_back
        self._assessment = assessment
        self._board = CrosswordBoard()
        self._timer = GameTimer()
        self._completed = False
        self._clue_labels: dict[ClueKey, _ClueLabel] = {}
        self._active_key: ClueKey | None = None
        self._completed_keys: set[ClueKey] = set()

        layout = QVBoxLayout(self)
        configure_screen_layout(layout)
        layout.setContentsMargins(36, 26, 36, 28)
        layout.setSpacing(16)

        self._header = ScreenHeader("Crossword", "Loading puzzle...")
        self._status = QLabel("")
        self._status.setObjectName("Muted")
        self._status.setWordWrap(True)

        layout.addWidget(self._header)
        layout.addWidget(self._build_play_page(on_back), 1)
        layout.addWidget(self._status)

        self._board.active_clue_changed.connect(self._handle_active_clue)
        self._board.changed.connect(self._handle_board_changed)
        self._board.completed.connect(self._complete)

    def refresh(self) -> None:
        """Entry point called by navigation when the Crossword screen is shown."""
        self._load_puzzle()

    def _build_play_page(self, on_back: Callable[[], None]) -> QWidget:
        page = QWidget()
        page_layout = QHBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(24)

        board_panel = PanelCard()
        board_layout = QVBoxLayout(board_panel)
        board_layout.setContentsMargins(20, 20, 20, 20)
        board_scroll = QScrollArea()
        board_scroll.setObjectName("CrosswordBoardViewport")
        board_scroll.setWidget(self._board)
        board_scroll.setWidgetResizable(False)
        board_scroll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        board_scroll.setFrameShape(QFrame.Shape.NoFrame)
        board_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        board_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        board_layout.addWidget(board_scroll)

        clues_panel = PanelCard()
        clues_panel.setMinimumWidth(360)
        clues_panel.setMaximumWidth(430)
        clues_layout = QVBoxLayout(clues_panel)
        clues_layout.setContentsMargins(22, 22, 14, 22)
        clues_layout.setSpacing(14)

        # Controls sit cleanly above the clue list.
        finish_button = PrimaryButton("Finish Assessment")
        finish_button.clicked.connect(self._finish_early)
        back_button = GhostButton("Back")
        back_button.clicked.connect(lambda: self._leave(self._on_back))
        new_game_button = GhostButton("New Game")
        new_game_button.clicked.connect(lambda: self._leave(self._on_new_game))
        games_button = GhostButton("Games")
        games_button.clicked.connect(lambda: self._leave(self._on_select_game))
        home_button = GhostButton("Home")
        home_button.clicked.connect(lambda: self._leave(self._on_home))
        controls = QHBoxLayout()
        controls.setSpacing(12)
        controls.addWidget(self._timer)
        controls.addStretch(1)
        controls.addWidget(finish_button)
        navigation = QGridLayout()
        navigation.setHorizontalSpacing(8)
        navigation.setVerticalSpacing(8)
        navigation.addWidget(back_button, 0, 0)
        navigation.addWidget(new_game_button, 0, 1)
        navigation.addWidget(games_button, 1, 0)
        navigation.addWidget(home_button, 1, 1)

        self._progress = QLabel("")
        self._progress.setObjectName("SectionTitle")

        # Scrollable Across / Down clue list.
        clue_container = QWidget()
        clue_container.setObjectName("CrosswordClueContainer")
        container_layout = QVBoxLayout(clue_container)
        container_layout.setContentsMargins(0, 0, 8, 0)
        container_layout.setSpacing(10)
        across_title = QLabel("Across")
        across_title.setObjectName("HeroKicker")
        self._across_layout = QVBoxLayout()
        self._across_layout.setSpacing(4)
        down_title = QLabel("Down")
        down_title.setObjectName("HeroKicker")
        self._down_layout = QVBoxLayout()
        self._down_layout.setSpacing(4)
        container_layout.addWidget(across_title)
        container_layout.addLayout(self._across_layout)
        container_layout.addSpacing(18)
        container_layout.addWidget(down_title)
        container_layout.addLayout(self._down_layout)
        container_layout.addStretch(1)

        scroll = QScrollArea()
        scroll.setObjectName("CrosswordCluePanel")
        scroll.setWidget(clue_container)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        clues_layout.addLayout(controls)
        clues_layout.addLayout(navigation)
        clues_layout.addWidget(self._progress)
        clues_layout.addWidget(scroll, 1)

        page_layout.addWidget(board_panel, 1)
        page_layout.addWidget(clues_panel)
        return page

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
            show_error(self, "Crossword Error", str(exc))
            return

        content = puzzle.content
        if not isinstance(content, CrosswordPuzzle):
            self._status.setText("Loaded puzzle is not a Crossword puzzle.")
            return

        self._state.current_puzzle = puzzle
        self._state.elapsed_seconds = 0
        self._state.completed = False
        self._state.last_error = None
        self._completed = False
        self._completed_keys = set()
        self._active_key = None

        self._board.load_puzzle(content)
        self._render_clues(content.clues)
        self._status.setText("Type answers into the grid. Use arrows and Tab to move.")
        self._timer.start()
        if self._assessment is not None:
            self._assessment.start_session(
                self._assessment_snapshot,
                self._handle_assessment_terminated,
            )

    def _handle_active_clue(self, number: int, direction: str) -> None:
        self._active_key = (number, direction)
        self._refresh_clue_labels()

    def _handle_board_changed(self, conflicts: int, completed: int, total: int) -> None:
        self._completed_keys = self._board.completed_clues()
        self._progress.setText(f"Solved {completed} of {total}")
        self._refresh_clue_labels()
        if conflicts:
            self._status.setText(f"{conflicts} incorrect letter(s) highlighted.")
        else:
            self._status.setText("No conflicts.")
        self._record_assessment_progress()

    def _complete(self) -> None:
        self._finish(completed=True, reason="Completed")

    def _finish_early(self) -> None:
        self._finish(completed=False, reason="Finished early")

    def _leave(self, destination: Callable[[], None]) -> None:
        self._finish(completed=False, reason="Left game", destination=destination)

    def _finish(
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
        result = build_result(self._score_metrics(completed=completed), difficulty, reason=reason)

        puzzle = self._state.current_puzzle
        if puzzle is not None:
            try:
                self._service.complete(
                    self._state.user_id,
                    puzzle.puzzle_id,
                    elapsed_seconds=self._state.elapsed_seconds,
                )
            except EngineError as exc:
                self._state.last_error = str(exc)
                show_error(self, "Crossword Error", str(exc))
        if self._assessment is not None:
            self._assessment.end_session()
        if destination is not None:
            destination()
        else:
            self._on_complete(result)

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
        self._status.setText(
            f"Assessment ended and responses were saved ({reason.value})."
        )
        difficulty = self._state.selected_difficulty
        game = self._state.selected_game
        if difficulty is not None and game is not None:
            self._on_complete(
                AssessmentResult(
                    game=game,
                    difficulty=difficulty,
                    score=snapshot.score,
                    completion_percent=snapshot.completion_percent,
                    elapsed_seconds=snapshot.elapsed_seconds,
                    completed=False,
                    reason=f"Assessment ended: {reason.value}",
                )
            )

    def _record_assessment_progress(self) -> None:
        if self._assessment is not None:
            self._assessment.record_progress()

    def _assessment_snapshot(self) -> AssessmentSnapshot:
        puzzle = self._state.current_puzzle
        difficulty = self._state.selected_difficulty
        game = self._state.selected_game
        if puzzle is None or difficulty is None or game is None:
            raise RuntimeError("Crossword assessment state is incomplete")
        values: dict[str, JsonValue] = {}
        for (row, col), letter in self._board.values().items():
            if letter:
                values[f"{row},{col}"] = letter
        solved_clues: list[JsonValue] = []
        for number, direction in self._completed_keys:
            solved_clues.append(f"{number}:{direction}")
        metrics = self._score_metrics(completed=False)
        return AssessmentSnapshot(
            user_id=self._state.user_id,
            game=game,
            puzzle_id=puzzle.puzzle_id,
            difficulty=difficulty,
            elapsed_seconds=self._timer.elapsed_seconds,
            entered_answers={"letters": values, "solved_clues": solved_clues},
            score=calculate_score(metrics),
            completion_percent=metrics.completion_percent,
            mistakes=len(self._board.conflict_cells()),
        )

    def _score_metrics(self, *, completed: bool) -> ScoreMetrics:
        total_clues = len(self._clue_labels)
        completion_percent = (
            (len(self._completed_keys) / total_clues) * 100 if total_clues else 0.0
        )
        return ScoreMetrics(
            game=Game.CROSSWORD,
            correct_items=len(self._completed_keys),
            total_items=total_clues,
            secondary_correct_items=self._board.correct_letter_count(),
            secondary_total_items=self._board.playable_cell_count(),
            completion_percent=completion_percent,
            elapsed_seconds=self._timer.elapsed_seconds,
            mistakes=len(self._board.conflict_cells()),
            completed=completed,
        )

    def _render_clues(self, clues: tuple[CrosswordClue, ...]) -> None:
        _clear_layout(self._across_layout)
        _clear_layout(self._down_layout)
        self._clue_labels.clear()
        across, down = split_clues(clues)
        for clue in across:
            label = self._clue_label(clue)
            self._across_layout.addWidget(label)
        for clue in down:
            label = self._clue_label(clue)
            self._down_layout.addWidget(label)
        self._refresh_clue_labels()

    def _clue_label(self, clue: CrosswordClue) -> _ClueLabel:
        label = _ClueLabel(clue)
        label.clicked.connect(self._board.select_clue)
        self._clue_labels[clue_key(clue)] = label
        return label

    def _refresh_clue_labels(self) -> None:
        for key, label in self._clue_labels.items():
            label.set_state(active=key == self._active_key, completed=key in self._completed_keys)


def _clear_layout(layout: QVBoxLayout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        if item is None:
            continue
        widget = item.widget()
        if widget is not None:
            widget.deleteLater()
