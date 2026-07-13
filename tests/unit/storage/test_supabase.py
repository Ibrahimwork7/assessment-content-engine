"""Tests for Supabase persistence and its durable offline queue."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
from uuid import UUID

from assessment_content_engine.storage.offline_queue import (
    enqueue_operation,
    load_operations,
)
from assessment_content_engine.storage.supabase import (
    authenticated_user_id,
    fetch_player_history,
    flush_offline_queue,
    save_assessment_record,
    security_event_row,
    upsert_profile,
)


@dataclass
class _Response:
    data: list[dict[str, object]]


class _FakeQuery:
    def __init__(self, client: _FakeClient, table: str) -> None:
        self.client = client
        self.table_name = table
        self.payload: dict[str, object] | None = None
        self.filters: list[tuple[str, object]] = []

    def select(self, *_columns: str) -> _FakeQuery:
        return self

    def eq(self, column: str, value: object) -> _FakeQuery:
        self.filters.append((column, value))
        return self

    def upsert(self, payload: dict[str, Any], **_kwargs: object) -> _FakeQuery:
        self.payload = payload
        return self

    def execute(self) -> _Response:
        if self.client.fail:
            raise ConnectionError("offline")
        if self.payload is not None:
            self.client.writes.append((self.table_name, self.payload))
            rows = self.client.rows.setdefault(self.table_name, [])
            row_id = self.payload.get("id")
            rows[:] = [row for row in rows if row.get("id") != row_id]
            rows.append(self.payload)
            return _Response([self.payload])
        rows = self.client.rows.get(self.table_name, [])
        filtered = [
            row
            for row in rows
            if all(row.get(column) == value for column, value in self.filters)
        ]
        return _Response(filtered)


class _FakeClient:
    def __init__(self, *, fail: bool = False) -> None:
        self.fail = fail
        self.rows: dict[str, list[dict[str, object]]] = {}
        self.writes: list[tuple[str, dict[str, object]]] = []

    def table(self, name: str) -> _FakeQuery:
        return _FakeQuery(self, name)


def _session(session_id: str = "00000000-0000-0000-0000-000000000001") -> dict[str, Any]:
    return {
        "id": session_id,
        "player_key": "local-player",
        "puzzle_id": "sudoku:test",
        "game": "sudoku",
        "started_at": "2026-07-13T10:00:00+00:00",
        "ended_at": "2026-07-13T10:01:00+00:00",
        "elapsed_seconds": 60,
        "completed": True,
    }


def test_saves_session_and_security_event_to_supabase(tmp_path: Path) -> None:
    client = _FakeClient()
    session = _session()
    event = security_event_row(str(session["id"]), "focus_lost", str(session["ended_at"]))

    save_assessment_record(
        session,
        [event],
        queue_path=tmp_path / "queue.json",
        client=client,
    )

    assert [table for table, _payload in client.writes] == [
        "assessment_sessions",
        "security_events",
    ]
    assert UUID(str(client.writes[1][1]["id"]))


def test_failed_write_is_queued_and_retried(tmp_path: Path) -> None:
    queue_path = tmp_path / "queue.json"
    save_assessment_record(
        _session(),
        [],
        queue_path=queue_path,
        client=_FakeClient(fail=True),
    )
    assert len(load_operations(queue_path)) == 1

    online_client = _FakeClient()
    assert flush_offline_queue(queue_path=queue_path, client=online_client) == 1
    assert load_operations(queue_path) == []
    assert online_client.writes[0][0] == "assessment_sessions"


def test_session_autosaves_coalesce_by_id(tmp_path: Path) -> None:
    queue_path = tmp_path / "queue.json"
    first = _session()
    latest = {**first, "elapsed_seconds": 90}

    enqueue_operation("upsert_assessment_session", first, path=queue_path)
    enqueue_operation("upsert_assessment_session", latest, path=queue_path)

    operations = load_operations(queue_path)
    assert len(operations) == 1
    assert operations[0]["payload"] == latest


def test_history_merges_remote_and_pending_sessions(tmp_path: Path) -> None:
    queue_path = tmp_path / "queue.json"
    client = _FakeClient()
    client.rows["assessment_sessions"] = [_session()]
    pending = {
        **_session("00000000-0000-0000-0000-000000000002"),
        "puzzle_id": "crossword:test",
        "game": "crossword",
    }
    enqueue_operation("upsert_assessment_session", pending, path=queue_path)

    history = fetch_player_history("local-player", queue_path=queue_path, client=client)

    assert {row["puzzle_id"] for row in history} == {
        "sudoku:test",
        "crossword:test",
    }


def test_profile_uses_auth_user_uuid(tmp_path: Path) -> None:
    client = _FakeClient()
    user_id = "8d79f90d-476f-4e31-82cb-a972426fff4c"

    upsert_profile(user_id, "Player One", queue_path=tmp_path / "queue.json", client=client)

    assert authenticated_user_id(user_id) == user_id
    assert authenticated_user_id("local-player") is None
    assert client.writes[0][0] == "profiles"
    assert client.writes[0][1]["full_name"] == "Player One"
