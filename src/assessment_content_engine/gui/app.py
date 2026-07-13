"""Main window and navigation shell for the PySide6 GUI."""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPropertyAnimation
from PySide6.QtWidgets import QMainWindow, QStackedWidget, QWidget

from assessment_content_engine.gui.assessment import AssessmentController, AssessmentMode
from assessment_content_engine.gui.assessment.storage import AssessmentStore
from assessment_content_engine.gui.components.dialogs import show_error
from assessment_content_engine.gui.puzzle_loader import PuzzleLoadThread
from assessment_content_engine.gui.scoring import AssessmentResult
from assessment_content_engine.gui.services.puzzle_service import PuzzleService
from assessment_content_engine.gui.state.session_state import SessionState
from assessment_content_engine.gui.views.crossword_view import CrosswordView
from assessment_content_engine.gui.views.difficulty_view import DifficultyView
from assessment_content_engine.gui.views.game_selection_view import GameSelectionView
from assessment_content_engine.gui.views.home_view import HomeView
from assessment_content_engine.gui.views.loading_view import PuzzleLoadingView
from assessment_content_engine.gui.views.puzzle_view import PuzzleView
from assessment_content_engine.gui.views.result_view import ResultView
from assessment_content_engine.gui.views.rules_view import RulesView
from assessment_content_engine.gui.views.sudoku_view import SudokuView
from assessment_content_engine.gui.views.word_search_view import WordSearchView
from assessment_content_engine.puzzle_engine import Game, Puzzle


class MainWindow(QMainWindow):
    """Production desktop shell for the game application."""

    def __init__(
        self,
        *,
        state: SessionState | None = None,
        puzzle_service: PuzzleService | None = None,
        assessment_mode: AssessmentMode = AssessmentMode.ASSESSMENT,
        assessment_store: AssessmentStore | None = None,
    ) -> None:
        super().__init__()
        self._state = state if state is not None else SessionState()
        self._puzzle_service = (
            puzzle_service if puzzle_service is not None else PuzzleService()
        )
        self._assessment = AssessmentController(
            self._state,
            self._puzzle_service,
            mode=assessment_mode,
            store=assessment_store,
        )
        self._stack = QStackedWidget()
        self._fade: QPropertyAnimation | None = None
        self._loader_thread: PuzzleLoadThread | None = None

        self.setWindowTitle("Assessment Content Engine")
        self.setMinimumSize(1100, 720)
        self.resize(1280, 800)
        self.setCentralWidget(self._stack)
        self._assessment.install(self)

        self._home = HomeView(
            self._state,
            on_start=self.show_game_selection,
            on_statistics=self.show_result,
        )
        self._game_selection = GameSelectionView(
            self._state,
            on_back=self.show_home,
            on_continue=self.show_difficulty,
        )
        self._difficulty = DifficultyView(
            self._state,
            on_back=self.show_game_selection,
            on_continue=self.show_rules,
        )
        self._rules = RulesView(
            self._state,
            on_back=self.show_difficulty,
            on_start=self.show_puzzle,
        )
        self._loading = PuzzleLoadingView(self._state)
        self._puzzle = PuzzleView(
            self._state,
            self._puzzle_service,
            on_back=self.show_difficulty,
            on_complete=self.show_result,
        )
        self._sudoku = SudokuView(
            self._state,
            self._puzzle_service,
            on_back=self.show_difficulty,
            on_return_to_games=self.show_game_selection,
            on_new_game=self.show_rules,
            assessment=self._assessment,
        )
        self._word_search = WordSearchView(
            self._state,
            self._puzzle_service,
            on_back=self.show_difficulty,
            on_complete=self.show_result,
            assessment=self._assessment,
        )
        self._crossword = CrosswordView(
            self._state,
            self._puzzle_service,
            on_back=self.show_difficulty,
            on_complete=self.show_result,
            assessment=self._assessment,
        )
        self._result = ResultView(self._state, on_home=self.show_home)

        for view in (
            self._home,
            self._game_selection,
            self._difficulty,
            self._rules,
            self._loading,
            self._puzzle,
            self._sudoku,
            self._word_search,
            self._crossword,
            self._result,
        ):
            self._stack.addWidget(view)

        self.show_home()

    @property
    def state(self) -> SessionState:
        """Return the active GUI session state."""
        return self._state

    def show_home(self) -> None:
        self._home.refresh()
        self._navigate(self._home)

    def show_game_selection(self) -> None:
        self._game_selection.refresh()
        self._navigate(self._game_selection)

    def show_difficulty(self) -> None:
        self._difficulty.refresh()
        self._navigate(self._difficulty)

    def show_rules(self) -> None:
        self._rules.refresh()
        self._navigate(self._rules)

    def show_puzzle(self) -> None:
        game = self._state.selected_game
        difficulty = self._state.selected_difficulty
        if game is None or difficulty is None:
            self.show_difficulty()
            return
        self._state.current_puzzle = None
        self._loading.refresh()
        self._navigate(self._loading)
        thread = PuzzleLoadThread(
            self._puzzle_service,
            game,
            difficulty,
            self._state.user_id,
        )
        thread.loaded.connect(self._handle_puzzle_loaded)
        thread.failed.connect(self._handle_puzzle_failed)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._clear_loader)
        self._loader_thread = thread
        thread.start()

    def _handle_puzzle_loaded(self, puzzle: object) -> None:
        if not isinstance(puzzle, Puzzle):
            self._handle_puzzle_failed("Puzzle loader returned an invalid result.")
            return
        self._state.current_puzzle = puzzle
        self._open_selected_puzzle()

    def _handle_puzzle_failed(self, message: str) -> None:
        self._state.last_error = message
        show_error(self, "Puzzle Error", message)
        self.show_rules()

    def _clear_loader(self) -> None:
        self._loader_thread = None

    def _open_selected_puzzle(self) -> None:
        """Generate and display the selected puzzle after the loading view paints."""
        # Each implemented game has a dedicated screen; others use the generic view.
        if self._state.selected_game is Game.SUDOKU:
            self._sudoku.refresh()
            self._navigate(self._sudoku)
        elif self._state.selected_game is Game.WORD_SEARCH:
            self._word_search.refresh()
            self._navigate(self._word_search)
        elif self._state.selected_game is Game.CROSSWORD:
            self._crossword.refresh()
            self._navigate(self._crossword)
        else:
            self._puzzle.refresh()
            self._navigate(self._puzzle)

    def show_result(self, result: AssessmentResult | None = None) -> None:
        if result is not None:
            self._result.set_result(result)
        self._result.refresh()
        self._navigate(self._result)

    def _navigate(self, widget: QWidget) -> None:
        self._stack.setCurrentWidget(widget)
        self._fade = QPropertyAnimation(widget, b"windowOpacity", self)
        self._fade.setDuration(140)
        self._fade.setStartValue(0.88)
        self._fade.setEndValue(1.0)
        self._fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._fade.start()
