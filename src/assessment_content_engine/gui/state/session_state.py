"""Session state for the desktop GUI."""

from __future__ import annotations

from dataclasses import dataclass

from assessment_content_engine.domain import Difficulty
from assessment_content_engine.puzzle_engine import Game, Puzzle


@dataclass(slots=True)
class SessionState:
    """Mutable state for one local GUI session."""

    user_id: str = "local-player"
    selected_game: Game | None = None
    selected_difficulty: Difficulty | None = None
    current_puzzle: Puzzle | None = None
    elapsed_seconds: int = 0
    completed: bool = False
    last_error: str | None = None

    def reset_puzzle(self) -> None:
        """Clear transient puzzle state before loading a new puzzle."""
        self.current_puzzle = None
        self.elapsed_seconds = 0
        self.completed = False
        self.last_error = None
