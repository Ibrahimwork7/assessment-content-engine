"""Complete Word Search game screen.

Composes the Word Search grid, timer, and design-system components into a
playable screen. Puzzle loading and completion recording go through
``PuzzleService`` only; the view holds no backend, dataset, or generation logic.
Word matching happens here (against the puzzle's placements); the grid component
only reports the geometric selection.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from assessment_content_engine.core import EngineError
from assessment_content_engine.domain import WordSearchPuzzle
from assessment_content_engine.domain.word_search import WordPlacement
from assessment_content_engine.gui.components.buttons import GhostButton, PrimaryButton
from assessment_content_engine.gui.components.cards import PanelCard
from assessment_content_engine.gui.components.dialogs import show_error
from assessment_content_engine.gui.components.layout import ScreenHeader, configure_screen_layout
from assessment_content_engine.gui.components.timer import GameTimer
from assessment_content_engine.gui.components.word_search_grid import Cell, WordSearchGrid
from assessment_content_engine.gui.services.puzzle_service import PuzzleService
from assessment_content_engine.gui.state.session_state import SessionState

_PLAY_PAGE = 0
_PAUSED_PAGE = 1


def placement_cells(placement: WordPlacement) -> list[Cell]:
    """Return the ordered cells a placed word occupies."""
    return [
        (placement.row + placement.d_row * i, placement.col + placement.d_col * i)
        for i in range(len(placement.word))
    ]


def match_placement(
    path: list[Cell], placements: Iterable[WordPlacement]
) -> WordPlacement | None:
    """Return the placement whose cells equal the path (forward or reversed)."""
    reversed_path = list(reversed(path))
    for placement in placements:
        cells = placement_cells(placement)
        if cells == path or cells == reversed_path:
            return placement
    return None


class WordSearchView(QWidget):
    """Playable Word Search screen driven entirely through PuzzleService."""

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
        self._grid = WordSearchGrid()
        self._timer = GameTimer()
        self._paused = False
        self._completed = False
        self._placements: tuple[WordPlacement, ...] = ()
        self._found_words: set[str] = set()

        layout = QVBoxLayout(self)
        configure_screen_layout(layout)

        self._header = ScreenHeader("Word Search", "Loading puzzle...")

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

        self._grid.selection_made.connect(self._handle_selection)

    # --- page construction -------------------------------------------------

    def _build_play_page(self) -> QWidget:
        page = QWidget()
        page_layout = QHBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(20)

        board_panel = PanelCard()
        board_layout = QVBoxLayout(board_panel)
        board_layout.setContentsMargins(24, 24, 24, 24)
        board_layout.addWidget(self._grid, alignment=Qt.AlignmentFlag.AlignCenter)

        words_panel = PanelCard()
        words_panel.setMaximumWidth(300)
        words_layout = QVBoxLayout(words_panel)
        words_layout.setContentsMargins(24, 24, 24, 24)
        words_layout.setSpacing(10)

        self._progress = QLabel("")
        self._progress.setObjectName("SectionTitle")
        remaining_title = QLabel("To Find")
        remaining_title.setObjectName("HeroKicker")
        self._remaining_layout = QVBoxLayout()
        self._remaining_layout.setSpacing(4)
        found_title = QLabel("Found")
        found_title.setObjectName("HeroKicker")
        self._found_layout = QVBoxLayout()
        self._found_layout.setSpacing(4)

        words_layout.addWidget(self._progress)
        words_layout.addWidget(remaining_title)
        words_layout.addLayout(self._remaining_layout)
        words_layout.addWidget(found_title)
        words_layout.addLayout(self._found_layout)
        words_layout.addStretch(1)

        page_layout.addWidget(board_panel, 1)
        page_layout.addWidget(words_panel)
        return page

    def _build_paused_page(self) -> QWidget:
        page = PanelCard()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(28, 40, 28, 40)
        page_layout.setSpacing(18)
        title = QLabel("Paused")
        title.setObjectName("ScreenTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint = QLabel("The grid is hidden and selection is disabled while paused.")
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

    # --- lifecycle ---------------------------------------------------------

    def refresh(self) -> None:
        """Entry point called by navigation when the Word Search screen is shown."""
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
            show_error(self, "Word Search Error", str(exc))
            return

        content = puzzle.content
        if not isinstance(content, WordSearchPuzzle):
            self._status.setText("Loaded puzzle is not a Word Search puzzle.")
            return

        self._state.current_puzzle = puzzle
        self._state.elapsed_seconds = 0
        self._state.completed = False
        self._state.last_error = None
        self._completed = False
        self._paused = False
        self._placements = content.words
        self._found_words = set()

        self._grid.load_grid(content.grid)
        self._render_word_lists()
        self._pause_button.setText("Pause")
        self._pause_button.setEnabled(True)
        self._stack.setCurrentIndex(_PLAY_PAGE)
        self._status.setText("Click and drag across letters to find the hidden words.")
        self._timer.start()

    # --- interaction -------------------------------------------------------

    def _handle_selection(self, cells: list[Cell]) -> None:
        if self._paused or self._completed:
            return
        placement = match_placement(cells, self._placements)
        if placement is None:
            self._grid.flash_invalid(cells)
            return
        if placement.word in self._found_words:
            return  # duplicate word ignored
        self._found_words.add(placement.word)
        self._grid.mark_found(placement_cells(placement))
        self._render_word_lists()
        if len(self._found_words) == len(self._placements):
            self._complete()

    def _toggle_pause(self) -> None:
        if self._completed:
            return
        self._paused = not self._paused
        self._grid.set_paused(self._paused)
        if self._paused:
            self._timer.pause()
            self._pause_button.setText("Resume")
            self._stack.setCurrentIndex(_PAUSED_PAGE)
        else:
            self._timer.resume()
            self._pause_button.setText("Pause")
            self._stack.setCurrentIndex(_PLAY_PAGE)

    def _complete(self) -> None:
        self._completed = True
        self._timer.stop()
        self._state.elapsed_seconds = self._timer.elapsed_seconds
        self._state.completed = True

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
                show_error(self, "Word Search Error", str(exc))
        self._on_complete()

    # --- word list rendering ----------------------------------------------

    def _render_word_lists(self) -> None:
        total = len(self._placements)
        self._progress.setText(f"Found {len(self._found_words)} of {total}")
        _clear_layout(self._remaining_layout)
        _clear_layout(self._found_layout)
        for placement in sorted(self._placements, key=lambda p: p.word):
            label = QLabel(placement.word)
            if placement.word in self._found_words:
                label.setObjectName("Muted")
                self._found_layout.addWidget(label)
            else:
                self._remaining_layout.addWidget(label)


def _clear_layout(layout: QVBoxLayout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        if item is None:
            continue
        widget = item.widget()
        if widget is not None:
            widget.deleteLater()
