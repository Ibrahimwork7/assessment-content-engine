"""Game selection screen."""

from __future__ import annotations

from collections.abc import Callable
from functools import partial

from PySide6.QtWidgets import QGridLayout, QVBoxLayout

from assessment_content_engine.gui.components.background import GradientBackground
from assessment_content_engine.gui.components.buttons import GhostButton
from assessment_content_engine.gui.components.cards import GameCard
from assessment_content_engine.gui.components.layout import Header, configure_screen_layout
from assessment_content_engine.gui.state.session_state import SessionState
from assessment_content_engine.puzzle_engine import Game


class GameSelectionView(GradientBackground):
    """Select the active puzzle game."""

    def __init__(
        self,
        state: SessionState,
        *,
        on_back: Callable[[], None],
        on_continue: Callable[[], None],
    ) -> None:
        super().__init__()
        self._state = state
        self._on_continue = on_continue

        layout = QVBoxLayout(self)
        configure_screen_layout(layout)

        layout.addWidget(
            Header(
                "Select Game",
                "Pick a puzzle mode. Each game keeps its own completion history.",
                kicker="Game Library",
            )
        )

        grid = QGridLayout()
        grid.setSpacing(18)
        cards = (
            (Game.SUDOKU, "9", "Sudoku", "Number logic grid"),
            (Game.CROSSWORD, "C", "Crossword", "Clue-based word puzzle"),
            (Game.WORD_SEARCH, "W", "Word Search", "Find hidden words"),
        )
        for index, (game, badge, title_text, subtitle) in enumerate(cards):
            grid.addWidget(
                GameCard(
                    title=title_text,
                    subtitle=subtitle,
                    badge=badge,
                    accent=game.value,
                    on_click=partial(self._select, game),
                ),
                0,
                index,
            )
        layout.addLayout(grid)
        layout.addStretch(1)

        back = GhostButton("Back")
        back.clicked.connect(on_back)
        layout.addWidget(back)

    def refresh(self) -> None:
        return

    def _select(self, game: Game) -> None:
        self._state.selected_game = game
        self._state.reset_puzzle()
        self._on_continue()
