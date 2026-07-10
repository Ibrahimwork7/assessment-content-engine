"""Difficulty selection screen."""

from __future__ import annotations

from collections.abc import Callable
from functools import partial

from PySide6.QtWidgets import QGridLayout, QVBoxLayout

from assessment_content_engine.domain import Difficulty
from assessment_content_engine.gui.components.background import GradientBackground
from assessment_content_engine.gui.components.buttons import GhostButton
from assessment_content_engine.gui.components.cards import DifficultyCard
from assessment_content_engine.gui.components.layout import Header, configure_screen_layout
from assessment_content_engine.gui.state.session_state import SessionState


class DifficultyView(GradientBackground):
    """Select puzzle difficulty."""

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
        self._cards: list[DifficultyCard] = []

        layout = QVBoxLayout(self)
        configure_screen_layout(layout)

        self._header = Header(
            "Select Difficulty",
            "Choose the intensity for this run.",
            kicker="Challenge Level",
        )
        layout.addWidget(self._header)

        grid = QGridLayout()
        grid.setSpacing(18)
        cards = (
            (Difficulty.EASY, "I", "Easy", "A relaxed warm-up"),
            (Difficulty.MEDIUM, "II", "Medium", "A balanced challenge"),
            (Difficulty.HARD, "III", "Hard", "Sharper solving required"),
            (Difficulty.EXPERT, "IV", "Expert", "Built for mastery"),
        )
        for index, (difficulty, badge, title, subtitle) in enumerate(cards):
            card = DifficultyCard(
                title=title,
                subtitle=subtitle,
                badge=badge,
                accent="default",
                on_click=partial(self._select, difficulty),
            )
            self._cards.append(card)
            grid.addWidget(card, index // 2, index % 2)
        layout.addLayout(grid)
        layout.addStretch(1)

        back = GhostButton("Back")
        back.clicked.connect(on_back)
        layout.addWidget(back)

    def refresh(self) -> None:
        if self._state.selected_game is None:
            game = "Puzzle"
            accent = "default"
        else:
            game = self._state.selected_game.value.replace("_", " ").title()
            accent = self._state.selected_game.value
        self._header.set_title(f"{game} Difficulty")
        for card in self._cards:
            card.setProperty("accent", accent)
            card.style().unpolish(card)
            card.style().polish(card)

    def _select(self, difficulty: Difficulty) -> None:
        self._state.selected_difficulty = difficulty
        self._state.reset_puzzle()
        self._on_continue()
