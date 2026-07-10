"""GUI-facing service wrapper around the Puzzle Engine."""

from __future__ import annotations

from assessment_content_engine.domain import Difficulty
from assessment_content_engine.puzzle_engine import (
    Game,
    PlayerHistoryEntry,
    PlayerStatistics,
    Puzzle,
    get_next_puzzle,
    get_player_statistics,
    mark_completed,
)


class PuzzleService:
    """Thin GUI adapter over the existing Puzzle Engine API."""

    def next_puzzle(self, game: Game, difficulty: Difficulty, user_id: str) -> Puzzle:
        """Return the next puzzle for the active player."""
        return get_next_puzzle(game, difficulty, user_id)

    def complete(
        self,
        user_id: str,
        puzzle_id: str,
        *,
        elapsed_seconds: int,
    ) -> PlayerHistoryEntry:
        """Record a completed puzzle through the Puzzle Engine."""
        return mark_completed(
            user_id,
            puzzle_id,
            elapsed_seconds=elapsed_seconds,
        )

    def statistics(self, user_id: str) -> PlayerStatistics:
        """Return local player statistics through the Puzzle Engine."""
        return get_player_statistics(user_id)
