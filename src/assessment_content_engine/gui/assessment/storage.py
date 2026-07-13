"""Assessment persistence adapters for the controller."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Protocol

from assessment_content_engine.gui.assessment.models import (
    AssessmentEvent,
    AssessmentMode,
    AssessmentSnapshot,
    JsonObject,
)
from assessment_content_engine.storage.offline_queue import JsonValue as StorageJsonValue
from assessment_content_engine.storage.supabase import (
    StorageClient,
    authenticated_user_id,
    register_active_session,
    release_active_session,
    save_assessment_record,
    security_event_row,
    utc_now,
)


class AssessmentStore(Protocol):
    """Persistence contract consumed by the assessment controller."""

    def save_progress(
        self,
        session_id: str,
        mode: AssessmentMode,
        snapshot: AssessmentSnapshot,
        events: tuple[AssessmentEvent, ...],
    ) -> None: ...

    def submit(
        self,
        session_id: str,
        mode: AssessmentMode,
        snapshot: AssessmentSnapshot,
        events: tuple[AssessmentEvent, ...],
    ) -> None: ...


class SupabaseAssessmentStore:
    """Persist assessment lifecycle records remotely with durable retries."""

    def __init__(
        self,
        *,
        queue_path: Path | None = None,
        client: StorageClient | None = None,
    ) -> None:
        self._queue_path = queue_path
        self._client = client

    def save_progress(
        self,
        session_id: str,
        mode: AssessmentMode,
        snapshot: AssessmentSnapshot,
        events: tuple[AssessmentEvent, ...],
    ) -> None:
        """Insert or update an active assessment session."""
        register_active_session(snapshot.user_id, snapshot.puzzle_id, session_id)
        self._save(session_id, mode, snapshot, events, submitted=False)

    def submit(
        self,
        session_id: str,
        mode: AssessmentMode,
        snapshot: AssessmentSnapshot,
        events: tuple[AssessmentEvent, ...],
    ) -> None:
        """Finalize an assessment session and release its active mapping."""
        try:
            self._save(session_id, mode, snapshot, events, submitted=True)
        finally:
            release_active_session(snapshot.user_id, snapshot.puzzle_id)

    def _save(
        self,
        session_id: str,
        mode: AssessmentMode,
        snapshot: AssessmentSnapshot,
        events: tuple[AssessmentEvent, ...],
        *,
        submitted: bool,
    ) -> None:
        started_at = next(
            (event.timestamp for event in events if event.name == "Assessment Started"),
            utc_now(),
        )
        ended_at = events[-1].timestamp if submitted and events else None
        end_reason = None
        if submitted:
            end_reason = (
                snapshot.reason.value
                if snapshot.reason is not None
                else "completed"
                if snapshot.completed
                else "submitted"
            )
        violations = 1 if snapshot.reason is not None else 0
        session: dict[str, StorageJsonValue] = {
            "id": session_id,
            "user_id": authenticated_user_id(snapshot.user_id),
            "player_key": snapshot.user_id,
            "puzzle_id": snapshot.puzzle_id,
            "mode": mode.value,
            "game": snapshot.game.value,
            "difficulty": snapshot.difficulty.value,
            "started_at": started_at,
            "ended_at": ended_at,
            "elapsed_seconds": snapshot.elapsed_seconds,
            "completed": snapshot.completed,
            "end_reason": end_reason,
            "score": snapshot.score,
            "completion_percentage": snapshot.completion_percent,
            "mistakes": snapshot.mistakes,
            "security_violations": violations,
            "entered_answers": snapshot.entered_answers,
        }
        security_events = (
            [security_event_row(session_id, snapshot.reason.value, ended_at or utc_now())]
            if snapshot.reason is not None and submitted
            else []
        )
        save_assessment_record(
            session,
            security_events,
            queue_path=self._queue_path,
            client=self._client,
        )


class LocalAssessmentStore:
    """Path-injected test store retained for deterministic unit tests."""

    def __init__(self, path: Path) -> None:
        self._path = path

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
