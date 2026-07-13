"""Reusable event logger for assessment sessions."""

from __future__ import annotations

from assessment_content_engine.gui.assessment.models import AssessmentEvent, JsonObject


class AssessmentEventLogger:
    """Keep an in-memory ordered audit trail for the active session."""

    def __init__(self) -> None:
        self._entries: list[AssessmentEvent] = []

    def clear(self) -> None:
        """Remove all events."""
        self._entries.clear()

    def record(self, name: str, details: JsonObject | None = None) -> AssessmentEvent:
        """Append and return a timestamped event."""
        event = AssessmentEvent.create(name, details)
        self._entries.append(event)
        return event

    @property
    def entries(self) -> tuple[AssessmentEvent, ...]:
        """Return the ordered audit trail."""
        return tuple(self._entries)
