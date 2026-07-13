"""Plain Supabase persistence helpers for assessments and player history."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol, cast
from uuid import UUID, uuid4, uuid5

from assessment_content_engine.storage.offline_queue import (
    JsonValue,
    QueueItem,
    enqueue_operation,
    load_operations,
    queued_session_payloads,
    replace_operations,
)
from assessment_content_engine.supabase.client import get_supabase_client

LOGGER = logging.getLogger(__name__)
_SECURITY_EVENT_NAMESPACE = UUID("81ef18d0-7393-4ea8-917f-b17f707f4e72")
_ACTIVE_SESSIONS: dict[tuple[str, str], str] = {}


class Query(Protocol):
    def select(self, *columns: str) -> Query: ...
    def eq(self, column: str, value: object) -> Query: ...
    def upsert(self, payload: dict[str, JsonValue], **kwargs: object) -> Query: ...
    def execute(self) -> object: ...


class StorageClient(Protocol):
    def table(self, name: str) -> Query: ...


def get_storage_client() -> StorageClient:
    """Return the configured backend client behind a narrow testable protocol."""
    return cast(StorageClient, get_supabase_client())


def authenticated_user_id(player_key: str) -> str | None:
    """Treat UUID player identities as authenticated auth.users identifiers."""
    try:
        return str(UUID(player_key))
    except ValueError:
        return None


def upsert_profile(
    user_id: str,
    full_name: str | None,
    *,
    queue_path: Path | None = None,
    client: StorageClient | None = None,
) -> None:
    """Create or update the profile attached to an authenticated auth.users row."""
    normalized_user_id = str(UUID(user_id))
    profile: dict[str, JsonValue] = {
        "id": normalized_user_id,
        "full_name": full_name,
        "created_at": utc_now(),
    }
    flush_offline_queue(queue_path=queue_path, client=client)
    _send_or_queue("upsert_profile", profile, queue_path=queue_path, client=client)


def register_active_session(player_key: str, puzzle_id: str, session_id: str) -> None:
    """Associate Puzzle Engine completion writes with the active assessment row."""
    _ACTIVE_SESSIONS[(player_key, puzzle_id)] = session_id


def release_active_session(player_key: str, puzzle_id: str) -> None:
    """Forget a terminal assessment row association."""
    _ACTIVE_SESSIONS.pop((player_key, puzzle_id), None)


def save_assessment_record(
    session: dict[str, JsonValue],
    security_events: list[dict[str, JsonValue]],
    *,
    queue_path: Path | None = None,
    client: StorageClient | None = None,
) -> None:
    """Upsert one session and its security events, queueing failed writes durably."""
    flush_offline_queue(queue_path=queue_path, client=client)
    _send_or_queue(
        "upsert_assessment_session",
        session,
        queue_path=queue_path,
        client=client,
    )
    for event in security_events:
        _send_or_queue(
            "upsert_security_event",
            event,
            queue_path=queue_path,
            client=client,
        )


def record_player_completion(
    player_key: str,
    puzzle_id: str,
    game: str,
    completed_at: str,
    elapsed_seconds: int | None,
    *,
    queue_path: Path | None = None,
    client: StorageClient | None = None,
) -> str:
    """Persist the Puzzle Engine's terminal history marker without changing its API."""
    session_id = _ACTIVE_SESSIONS.get((player_key, puzzle_id), str(uuid4()))
    session: dict[str, JsonValue] = {
        "id": session_id,
        "user_id": authenticated_user_id(player_key),
        "player_key": player_key,
        "puzzle_id": puzzle_id,
        "game": game,
        "started_at": completed_at,
        "ended_at": completed_at,
        "elapsed_seconds": elapsed_seconds,
        "completed": True,
        "end_reason": "completed",
    }
    save_assessment_record(session, [], queue_path=queue_path, client=client)
    return session_id


def fetch_player_history(
    player_key: str,
    *,
    queue_path: Path | None = None,
    client: StorageClient | None = None,
) -> list[dict[str, JsonValue]]:
    """Fetch terminal sessions and merge any writes still waiting offline."""
    flush_offline_queue(queue_path=queue_path, client=client)
    remote: list[dict[str, JsonValue]] = []
    try:
        active_client = client if client is not None else get_storage_client()
        response = (
            active_client.table("assessment_sessions")
            .select("player_key", "game", "puzzle_id", "ended_at", "elapsed_seconds")
            .eq("player_key", player_key)
            .execute()
        )
        data = getattr(response, "data", [])
        if isinstance(data, list):
            remote = [cast(dict[str, JsonValue], row) for row in data if isinstance(row, dict)]
    except Exception:
        LOGGER.warning("Supabase history unavailable; using queued records", exc_info=True)

    pending = [
        row
        for row in queued_session_payloads(queue_path)
        if row.get("player_key") == player_key and isinstance(row.get("ended_at"), str)
    ]
    by_puzzle: dict[str, dict[str, JsonValue]] = {}
    for row in [*remote, *pending]:
        puzzle_id = row.get("puzzle_id")
        if isinstance(puzzle_id, str) and isinstance(row.get("ended_at"), str):
            by_puzzle[puzzle_id] = row
    return sorted(by_puzzle.values(), key=lambda row: str(row.get("ended_at", "")))


def flush_offline_queue(
    *,
    queue_path: Path | None = None,
    client: StorageClient | None = None,
) -> int:
    """Retry queued writes in order and retain only operations that still fail."""
    operations = load_operations(queue_path)
    if not operations:
        return 0
    try:
        active_client = client if client is not None else get_storage_client()
    except Exception:
        return 0

    remaining: list[QueueItem] = []
    delivered = 0
    for item in operations:
        operation = item.get("operation")
        payload = item.get("payload")
        if not isinstance(operation, str) or not isinstance(payload, dict):
            continue
        try:
            _execute_operation(active_client, operation, payload)
            delivered += 1
        except Exception:
            remaining.append(item)
    replace_operations(remaining, path=queue_path)
    return delivered


def security_event_row(session_id: str, event_type: str, created_at: str) -> dict[str, JsonValue]:
    """Return a deterministic security-event row safe to upsert repeatedly."""
    event_id = uuid5(_SECURITY_EVENT_NAMESPACE, f"{session_id}:{event_type}:{created_at}")
    return {
        "id": str(event_id),
        "session_id": session_id,
        "event_type": event_type,
        "created_at": created_at,
    }


def utc_now() -> str:
    """Return an ISO-8601 UTC timestamp for storage rows."""
    return datetime.now(tz=UTC).isoformat()


def _send_or_queue(
    operation: str,
    payload: dict[str, JsonValue],
    *,
    queue_path: Path | None,
    client: StorageClient | None,
) -> None:
    try:
        active_client = client if client is not None else get_storage_client()
        _execute_operation(active_client, operation, payload)
    except Exception:
        LOGGER.warning("Supabase write queued for retry: %s", operation, exc_info=True)
        enqueue_operation(operation, payload, path=queue_path)


def _execute_operation(
    client: StorageClient,
    operation: str,
    payload: dict[str, JsonValue],
) -> None:
    table = {
        "upsert_assessment_session": "assessment_sessions",
        "upsert_security_event": "security_events",
        "upsert_profile": "profiles",
    }.get(operation)
    if table is None:
        raise ValueError(f"unsupported Supabase operation: {operation}")
    client.table(table).upsert(payload, on_conflict="id").execute()
