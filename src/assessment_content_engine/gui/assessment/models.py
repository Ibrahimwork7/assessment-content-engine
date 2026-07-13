"""Strongly typed assessment-session models."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum

from assessment_content_engine.domain import Difficulty
from assessment_content_engine.puzzle_engine import Game

JsonValue = None | bool | int | float | str | list["JsonValue"] | dict[str, "JsonValue"]
JsonObject = dict[str, JsonValue]


class AssessmentMode(StrEnum):
    """Execution mode for a puzzle session."""

    PRACTICE = "practice"
    ASSESSMENT = "assessment"


class TerminationReason(StrEnum):
    """Reasons a secure assessment can be ended by the application."""

    FOCUS_LOST = "focus_lost"
    WINDOW_MINIMIZED = "window_minimized"
    APPLICATION_CLOSED = "application_closed"


@dataclass(frozen=True, slots=True)
class AssessmentSnapshot:
    """Serializable state captured for autosave or automatic submission."""

    user_id: str
    game: Game
    puzzle_id: str
    difficulty: Difficulty
    elapsed_seconds: int
    entered_answers: JsonObject
    score: int
    completion_percent: float
    mistakes: int
    completed: bool = False
    reason: TerminationReason | None = None

    def with_reason(self, reason: TerminationReason) -> AssessmentSnapshot:
        """Return this snapshot with a termination reason attached."""
        return AssessmentSnapshot(
            user_id=self.user_id,
            game=self.game,
            puzzle_id=self.puzzle_id,
            difficulty=self.difficulty,
            elapsed_seconds=self.elapsed_seconds,
            entered_answers=self.entered_answers,
            score=self.score,
            completion_percent=self.completion_percent,
            mistakes=self.mistakes,
            completed=self.completed,
            reason=reason,
        )

    def to_json(self) -> JsonObject:
        """Return a JSON-compatible representation."""
        return {
            "user_id": self.user_id,
            "game": self.game.value,
            "puzzle_id": self.puzzle_id,
            "difficulty": self.difficulty.value,
            "elapsed_seconds": self.elapsed_seconds,
            "entered_answers": self.entered_answers,
            "score": self.score,
            "completion_percent": self.completion_percent,
            "mistakes": self.mistakes,
            "completed": self.completed,
            "reason": self.reason.value if self.reason is not None else None,
        }


@dataclass(frozen=True, slots=True)
class AssessmentEvent:
    """One timestamped event in an assessment audit trail."""

    name: str
    timestamp: str
    details: JsonObject

    @classmethod
    def create(cls, name: str, details: JsonObject | None = None) -> AssessmentEvent:
        """Create an event using a UTC ISO-8601 timestamp."""
        return cls(name, datetime.now(tz=UTC).isoformat(), details or {})

    def to_json(self) -> JsonObject:
        """Return a JSON-compatible representation."""
        return {"name": self.name, "timestamp": self.timestamp, "details": self.details}
