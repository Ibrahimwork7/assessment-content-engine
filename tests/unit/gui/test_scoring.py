"""Tests for gameplay scoring rules."""

from dataclasses import replace

import pytest

from assessment_content_engine.domain import Difficulty
from assessment_content_engine.gui.scoring import (
    ScoreMetrics,
    average_completion_seconds,
    calculate_score,
)
from assessment_content_engine.puzzle_engine import Game


@pytest.mark.parametrize("game", list(Game))
def test_no_correct_answers_always_scores_zero(game: Game) -> None:
    metrics = ScoreMetrics(
        game=game,
        difficulty=Difficulty.EASY,
        correct_items=0,
        total_items=10,
        secondary_correct_items=0,
        secondary_total_items=20,
        completion_percent=100.0,
        elapsed_seconds=0,
        completed=True,
    )

    assert calculate_score(metrics) == 0


@pytest.mark.parametrize("game", list(Game))
def test_full_accuracy_within_average_time_scores_full_marks(game: Game) -> None:
    benchmark = average_completion_seconds(game, Difficulty.MEDIUM)
    metrics = ScoreMetrics(
        game=game,
        difficulty=Difficulty.MEDIUM,
        correct_items=10,
        total_items=10,
        secondary_correct_items=20,
        secondary_total_items=20,
        completion_percent=100.0,
        elapsed_seconds=benchmark,
        completed=True,
    )

    assert calculate_score(metrics) == 10


@pytest.mark.parametrize("game", list(Game))
def test_mistakes_are_counted_but_never_reduce_score(game: Game) -> None:
    metrics = ScoreMetrics(
        game=game,
        difficulty=Difficulty.HARD,
        correct_items=6,
        total_items=10,
        secondary_correct_items=12,
        secondary_total_items=20,
        completion_percent=60.0,
        elapsed_seconds=300,
    )

    assert calculate_score(metrics) == calculate_score(
        replace(metrics, mistakes=100)
    )


def test_slow_complete_answer_retains_seventy_percent_accuracy_weight() -> None:
    metrics = ScoreMetrics(
        game=Game.SUDOKU,
        difficulty=Difficulty.EASY,
        correct_items=8,
        total_items=8,
        completion_percent=100.0,
        elapsed_seconds=1_000_000,
        completed=True,
    )

    assert calculate_score(metrics) == 7


def test_average_time_increases_with_each_difficulty() -> None:
    for game in Game:
        times = [average_completion_seconds(game, difficulty) for difficulty in Difficulty]
        assert times == sorted(times)
