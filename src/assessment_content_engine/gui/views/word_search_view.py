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
    QVBoxLayout,
    QWidget,
)

from assessment_content_engine.core import EngineError
from assessment_content_engine.domain import WordSearchPuzzle
from assessment_content_engine.domain.word_search import WordPlacement
from assessment_content_engine.gui.assessment import (
    AssessmentController,
    AssessmentSnapshot,
    JsonValue,
    TerminationReason,
)
from assessment_content_engine.gui.components.buttons import GhostButton, PrimaryButton
from assessment_content_engine.gui.components.cards import PanelCard
from assessment_content_engine.gui.components.dialogs import show_error
from assessment_content_engine.gui.components.layout import ScreenHeader, configure_screen_layout
from assessment_content_engine.gui.components.timer import GameTimer
from assessment_content_engine.gui.components.word_search_grid import Cell, WordSearchGrid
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
        self._grid = WordSearchGrid()
        self._timer = GameTimer()
        self._completed = False
        self._placements: tuple[WordPlacement, ...] = ()
        self._found_words: set[str] = set()

        layout = QVBoxLayout(self)
        configure_screen_layout(layout)

        self._header = ScreenHeader("Word Search", "Loading puzzle...")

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
        controls.setSpacing(14)
        controls.addWidget(self._timer)
        controls.addStretch(1)
        controls.addWidget(back_button)
        controls.addWidget(new_game_button)
        controls.addWidget(games_button)
        controls.addWidget(home_button)
        controls.addWidget(finish_button)

        self._play_page = self._build_play_page()

        self._status = QLabel("")
        self._status.setObjectName("Muted")
        self._status.setWordWrap(True)

        layout.addWidget(self._header)
        layout.addLayout(controls)
        layout.addWidget(self._play_page, 1)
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
        self._placements = content.words
        self._found_words = set()

        self._grid.load_grid(content.grid)
        self._render_word_lists()
        self._status.setText("Click and drag across letters to find the hidden words.")
        self._timer.start()
        if self._assessment is not None:
            self._assessment.start_session(
                self._assessment_snapshot,
                self._handle_assessment_terminated,
            )

    # --- interaction -------------------------------------------------------

    def _handle_selection(self, cells: list[Cell]) -> None:
        if self._completed:
            return
        placement = match_placement(cells, self._placements)
        if placement is None:
            self._grid.flash_invalid(cells)
            self._record_assessment_progress()
            return
        if placement.word in self._found_words:
            self._record_assessment_progress()
            return  # duplicate word ignored
        self._found_words.add(placement.word)
        self._grid.mark_found(placement_cells(placement))
        self._render_word_lists()
        if len(self._found_words) == len(self._placements):
            self._complete()
        else:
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
        self._grid.set_paused(True)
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
                show_error(self, "Word Search Error", str(exc))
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
        self._grid.set_paused(True)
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
            raise RuntimeError("Word Search assessment state is incomplete")
        found_words: list[JsonValue] = []
        for word in sorted(self._found_words):
            found_words.append(word)
        metrics = self._score_metrics(completed=False)
        return AssessmentSnapshot(
            user_id=self._state.user_id,
            game=game,
            puzzle_id=puzzle.puzzle_id,
            difficulty=difficulty,
            elapsed_seconds=self._timer.elapsed_seconds,
            entered_answers={"found_words": found_words},
            score=calculate_score(metrics),
            completion_percent=metrics.completion_percent,
            mistakes=0,
        )

    def _score_metrics(self, *, completed: bool) -> ScoreMetrics:
        total = len(self._placements)
        completion_percent = (len(self._found_words) / total) * 100 if total else 0.0
        return ScoreMetrics(
            game=Game.WORD_SEARCH,
            correct_items=len(self._found_words),
            total_items=total,
            completion_percent=completion_percent,
            elapsed_seconds=self._timer.elapsed_seconds,
            completed=completed,
        )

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
