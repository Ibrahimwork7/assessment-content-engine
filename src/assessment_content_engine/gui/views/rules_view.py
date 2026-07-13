"""Reusable pre-assessment rules screen."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout

from assessment_content_engine.gui.components.background import GradientBackground
from assessment_content_engine.gui.components.buttons import GhostButton, PrimaryButton
from assessment_content_engine.gui.components.cards import PanelCard
from assessment_content_engine.gui.components.layout import Header, configure_screen_layout
from assessment_content_engine.gui.state.session_state import SessionState
from assessment_content_engine.puzzle_engine import Game

_RULES = {
    Game.SUDOKU: (
        "Fill every empty cell.",
        "Each row must contain 1-9.",
        "Each column must contain 1-9.",
        "Each 3x3 box must contain 1-9.",
        "Notes mode is available.",
        "Leaving the game ends the attempt.",
    ),
    Game.WORD_SEARCH: (
        "Drag across letters in a straight line to select a word.",
        "Words may appear horizontally, vertically, or diagonally.",
        "Found words remain highlighted.",
        "Leaving the game ends the attempt.",
    ),
    Game.CROSSWORD: (
        "Select a clue, then type one letter in each cell.",
        "Across and Down answers share intersecting letters.",
        "Use the clue list to switch between Across and Down.",
        "Leaving the game ends the attempt.",
    ),
}


class RulesView(GradientBackground):
    """Display concise rules before one selected assessment starts."""

    def __init__(
        self,
        state: SessionState,
        *,
        on_back: Callable[[], None],
        on_start: Callable[[], None],
    ) -> None:
        super().__init__()
        self._state = state
        self._header = Header("Rules", "")

        layout = QVBoxLayout(self)
        configure_screen_layout(layout)
        layout.addWidget(self._header)

        panel = PanelCard()
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(30, 28, 30, 28)
        panel_layout.setSpacing(18)

        self._rules = QLabel("")
        self._rules.setObjectName("Muted")
        self._rules.setWordWrap(True)
        panel_layout.addWidget(self._rules)
        layout.addWidget(panel)
        layout.addStretch(1)

        back = GhostButton("Back")
        back.clicked.connect(on_back)
        start = PrimaryButton("Enter to Start")
        start.setMinimumHeight(52)
        start.clicked.connect(on_start)
        actions = QHBoxLayout()
        actions.setSpacing(14)
        actions.addWidget(back)
        actions.addWidget(start, 1)
        layout.addLayout(actions)

    def refresh(self) -> None:
        game = self._state.selected_game
        difficulty = self._state.selected_difficulty
        if game is None or difficulty is None:
            self._header.set_title("Assessment Rules")
            return
        game_name = game.value.replace("_", " ").title()
        self._header.set_title(f"{game_name} Rules")
        self._header.set_subtitle(difficulty.value.title())
        self._rules.setText(
            "\n\n".join(f"\u2022 {rule}" for rule in _RULES[game])
        )
