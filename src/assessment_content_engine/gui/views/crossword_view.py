"""Complete Crossword game screen."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from assessment_content_engine.core import EngineError
from assessment_content_engine.domain import CrosswordClue, CrosswordPuzzle, Direction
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
from assessment_content_engine.gui.services.puzzle_service import PuzzleService
from assessment_content_engine.gui.state.session_state import SessionState

_PLAY_PAGE = 0
_PAUSED_PAGE = 1


class _ClueLabel(QLabel):
    """Clickable clue label used by the Crossword view."""

    clicked = Signal(object)

    def __init__(self, clue: CrosswordClue) -> None:
        super().__init__(format_clue(clue))
        self.clue = clue
        self.setObjectName("Muted")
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
        on_complete: Callable[[], None],
    ) -> None:
        super().__init__()
        self._state = state
        self._service = service
        self._on_complete = on_complete
        self._board = CrosswordBoard()
        self._timer = GameTimer()
        self._paused = False
        self._completed = False
        self._clue_labels: dict[ClueKey, _ClueLabel] = {}
        self._active_key: ClueKey | None = None
        self._completed_keys: set[ClueKey] = set()

        layout = QVBoxLayout(self)
        configure_screen_layout(layout)

        self._header = ScreenHeader("Crossword", "Loading puzzle...")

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
        self._stack.addWidget(self._build_play_page())
        self._stack.addWidget(self._build_paused_page())

        self._status = QLabel("")
        self._status.setObjectName("Muted")
        self._status.setWordWrap(True)

        layout.addWidget(self._header)
        layout.addLayout(controls)
        layout.addWidget(self._stack, 1)
        layout.addWidget(self._status)

        self._board.active_clue_changed.connect(self._handle_active_clue)
        self._board.changed.connect(self._handle_board_changed)
        self._board.completed.connect(self._complete)

    def refresh(self) -> None:
        """Entry point called by navigation when the Crossword screen is shown."""
        self._load_puzzle()

    def _build_play_page(self) -> QWidget:
        page = QWidget()
        page_layout = QHBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(20)

        board_panel = PanelCard()
        board_layout = QVBoxLayout(board_panel)
        board_layout.setContentsMargins(24, 24, 24, 24)
        board_layout.addWidget(self._board, alignment=Qt.AlignmentFlag.AlignCenter)

        clues_panel = PanelCard()
        clues_panel.setMaximumWidth(380)
        clues_layout = QVBoxLayout(clues_panel)
        clues_layout.setContentsMargins(24, 24, 24, 24)
        clues_layout.setSpacing(12)

        self._progress = QLabel("")
        self._progress.setObjectName("SectionTitle")
        across_title = QLabel("Across")
        across_title.setObjectName("HeroKicker")
        self._across_layout = QVBoxLayout()
        self._across_layout.setSpacing(8)
        down_title = QLabel("Down")
        down_title.setObjectName("HeroKicker")
        self._down_layout = QVBoxLayout()
        self._down_layout.setSpacing(8)

        clues_layout.addWidget(self._progress)
        clues_layout.addWidget(across_title)
        clues_layout.addLayout(self._across_layout)
        clues_layout.addWidget(down_title)
        clues_layout.addLayout(self._down_layout)
        clues_layout.addStretch(1)

        page_layout.addWidget(board_panel, 1)
        page_layout.addWidget(clues_panel)
        return page

    def _build_paused_page(self) -> QWidget:
        page = PanelCard()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(28, 40, 28, 40)
        page_layout.setSpacing(18)
        title = QLabel("Paused")
        title.setObjectName("ScreenTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint = QLabel("The crossword is hidden and input is disabled while paused.")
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
        self._paused = False
        self._completed_keys = set()
        self._active_key = None

        self._board.load_puzzle(content)
        self._render_clues(content.clues)
        self._pause_button.setText("Pause")
        self._pause_button.setEnabled(True)
        self._stack.setCurrentIndex(_PLAY_PAGE)
        self._status.setText("Type answers into the grid. Use arrows and Tab to move.")
        self._timer.start()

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
            self._stack.setCurrentIndex(_PLAY_PAGE)

    def _complete(self) -> None:
        if self._completed:
            return
        self._completed = True
        self._timer.stop()
        self._board.set_paused(True)
        self._state.elapsed_seconds = self._timer.elapsed_seconds
        self._state.completed = True
        self._pause_button.setEnabled(False)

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
        self._on_complete()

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
