"""Reusable 0-10 assessment scoring for every GUI game."""

from __future__ import annotations

from dataclasses import dataclass

from assessment_content_engine.domain import Difficulty
from assessment_content_engine.puzzle_engine import Game


@dataclass(frozen=True, slots=True)
class ScoreMetrics:
    """Game-neutral scoring inputs produced by a game view."""

    game: Game
    correct_items: int
    total_items: int
    completion_percent: float
    elapsed_seconds: int
    mistakes: int = 0
    secondary_correct_items: int = 0
    secondary_total_items: int = 0
    completed: bool = False


@dataclass(frozen=True, slots=True)
class AssessmentResult:
    """Result data displayed after a completed or early-finished assessment."""

    game: Game
    difficulty: Difficulty
    score: int
    completion_percent: float
    elapsed_seconds: int
    completed: bool
    reason: str


def calculate_score(metrics: ScoreMetrics) -> int:
    """Return a normalized score from 0 through 10."""
    primary_ratio = _ratio(metrics.correct_items, metrics.total_items)
    completion_ratio = max(0.0, min(metrics.completion_percent / 100.0, 1.0))
    speed_ratio = _speed_ratio(metrics.game, metrics.elapsed_seconds)

    if metrics.game is Game.SUDOKU:
        raw = (
            primary_ratio * 5.0
            + completion_ratio * 2.0
            + (2.0 if metrics.completed else 0.0)
            + speed_ratio
            - metrics.mistakes * 0.75
        )
    elif metrics.game is Game.WORD_SEARCH:
        raw = primary_ratio * 7.0 + completion_ratio * 2.0 + speed_ratio
    else:
        secondary_ratio = _ratio(
            metrics.secondary_correct_items,
            metrics.secondary_total_items,
        )
        raw = (
            primary_ratio * 4.0
            + secondary_ratio * 4.0
            + completion_ratio
            + speed_ratio
        )
    return max(0, min(10, round(raw)))


def build_result(
    metrics: ScoreMetrics,
    difficulty: Difficulty,
    *,
    reason: str,
) -> AssessmentResult:
    """Build the shared result model from game metrics."""
    return AssessmentResult(
        game=metrics.game,
        difficulty=difficulty,
        score=calculate_score(metrics),
        completion_percent=max(0.0, min(metrics.completion_percent, 100.0)),
        elapsed_seconds=max(0, metrics.elapsed_seconds),
        completed=metrics.completed,
        reason=reason,
    )


def _ratio(correct: int, total: int) -> float:
    if total <= 0:
        return 0.0
    return max(0.0, min(correct / total, 1.0))


def _speed_ratio(game: Game, elapsed_seconds: int) -> float:
    target_seconds = {
        Game.SUDOKU: 900,
        Game.WORD_SEARCH: 600,
        Game.CROSSWORD: 1200,
    }[game]
    return max(0.0, 1.0 - max(elapsed_seconds, 0) / target_seconds)
