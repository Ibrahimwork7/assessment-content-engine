"""Reusable 0-10 assessment scoring for every GUI game."""

from __future__ import annotations

from dataclasses import dataclass

from assessment_content_engine.domain import Difficulty
from assessment_content_engine.puzzle_engine import Game


@dataclass(frozen=True, slots=True)
class ScoreMetrics:
    """Game-neutral scoring inputs produced by a game view."""

    game: Game
    difficulty: Difficulty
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
    has_correct_answer = metrics.correct_items > 0 or (
        metrics.game is Game.CROSSWORD and metrics.secondary_correct_items > 0
    )
    if not has_correct_answer:
        return 0

    accuracy_ratio = _ratio(metrics.correct_items, metrics.total_items)
    if metrics.game is Game.CROSSWORD and metrics.secondary_total_items > 0:
        accuracy_ratio = _ratio(
            metrics.secondary_correct_items,
            metrics.secondary_total_items,
        )
    benchmark = average_completion_seconds(metrics.game, metrics.difficulty)
    time_ratio = min(benchmark / max(metrics.elapsed_seconds, 1), 1.0)

    # Accuracy supplies 70% of the mark. Time supplies the remaining 30%, scaled
    # by accuracy so fast guesses can never earn marks on their own.
    raw = accuracy_ratio * 7.0 + accuracy_ratio * time_ratio * 3.0
    return max(0, min(10, round(raw)))


_AVERAGE_COMPLETION_SECONDS: dict[Game, dict[Difficulty, int]] = {
    Game.SUDOKU: {
        Difficulty.EASY: 120,
        Difficulty.MEDIUM: 240,
        Difficulty.HARD: 420,
        Difficulty.EXPERT: 600,
    },
    Game.WORD_SEARCH: {
        Difficulty.EASY: 180,
        Difficulty.MEDIUM: 300,
        Difficulty.HARD: 420,
        Difficulty.EXPERT: 600,
    },
    Game.CROSSWORD: {
        Difficulty.EASY: 300,
        Difficulty.MEDIUM: 480,
        Difficulty.HARD: 720,
        Difficulty.EXPERT: 900,
    },
}


def average_completion_seconds(game: Game, difficulty: Difficulty) -> int:
    """Return the expected completion time for one game and level."""
    return _AVERAGE_COMPLETION_SECONDS[game][difficulty]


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
