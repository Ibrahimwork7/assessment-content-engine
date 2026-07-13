"""Tests for gameplay scoring rules."""

from dataclasses import replace

import pytest

from assessment_content_engine.gui.scoring import ScoreMetrics, calculate_score
from assessment_content_engine.puzzle_engine import Game


@pytest.mark.parametrize("game", list(Game))
def test_no_correct_answers_always_scores_zero(game: Game) -> None:
    metrics = ScoreMetrics(
        game=game,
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
def test_elapsed_time_does_not_change_score(game: Game) -> None:
    metrics = ScoreMetrics(
        game=game,
        correct_items=5,
        total_items=10,
        secondary_correct_items=10,
        secondary_total_items=20,
        completion_percent=50.0,
        elapsed_seconds=0,
    )

    assert calculate_score(metrics) == calculate_score(
        replace(metrics, elapsed_seconds=100_000)
    )
