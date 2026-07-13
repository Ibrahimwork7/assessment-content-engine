"""Local durable storage for assessment progress and submissions."""

from __future__ import annotations

import json
from pathlib import Path

from assessment_content_engine.core import DATA_DIR, safe_join
from assessment_content_engine.gui.assessment.models import (
    AssessmentEvent,
    AssessmentMode,
    AssessmentSnapshot,
    JsonObject,
)


class LocalAssessmentStore:
    """Persist assessment records locally without adding backend infrastructure."""

    def __init__(self, path: Path | None = None) -> None:
        self._path = path if path is not None else safe_join(DATA_DIR, "assessment_sessions.json")

    @property
    def path(self) -> Path:
        """Return the configured storage path."""
        return self._path

    def save_progress(
        self,
        session_id: str,
        mode: AssessmentMode,
        snapshot: AssessmentSnapshot,
        events: tuple[AssessmentEvent, ...],
    ) -> None:
        """Save the latest non-terminal progress for a session."""
        self._write_record(session_id, mode, snapshot, events, submitted=False)

    def submit(
        self,
        session_id: str,
        mode: AssessmentMode,
        snapshot: AssessmentSnapshot,
        events: tuple[AssessmentEvent, ...],
    ) -> None:
        """Save a terminal assessment submission."""
        self._write_record(session_id, mode, snapshot, events, submitted=True)

    def _write_record(
        self,
        session_id: str,
        mode: AssessmentMode,
        snapshot: AssessmentSnapshot,
        events: tuple[AssessmentEvent, ...],
        *,
        submitted: bool,
    ) -> None:
        records = self._read_records()
        records[session_id] = {
            "session_id": session_id,
            "mode": mode.value,
            "submitted": submitted,
            "snapshot": snapshot.to_json(),
            "events": [event.to_json() for event in events],
        }
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(
            json.dumps(records, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )

    def _read_records(self) -> dict[str, JsonObject]:
        if not self._path.exists():
            return {}
        raw = json.loads(self._path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return {}
        return {str(key): value for key, value in raw.items() if isinstance(value, dict)}
