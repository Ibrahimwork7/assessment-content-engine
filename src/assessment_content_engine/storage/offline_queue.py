"""Durable local queue used only when Supabase writes cannot be delivered."""

from __future__ import annotations

import json
from pathlib import Path
from threading import Lock
from typing import cast

from assessment_content_engine.core import DATA_DIR

type JsonScalar = None | bool | int | float | str
type JsonValue = JsonScalar | list[JsonValue] | dict[str, JsonValue]
type QueueItem = dict[str, JsonValue]

OFFLINE_QUEUE_PATH = DATA_DIR / "supabase_offline_queue.json"
_QUEUE_LOCK = Lock()


def load_operations(path: Path | None = None) -> list[QueueItem]:
    """Return queued operations, tolerating a missing or malformed queue file."""
    queue_path = path if path is not None else OFFLINE_QUEUE_PATH
    if not queue_path.exists():
        return []
    try:
        raw = json.loads(queue_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    if not isinstance(raw, list):
        return []
    return [cast(QueueItem, item) for item in raw if isinstance(item, dict)]


def enqueue_operation(
    operation: str,
    payload: dict[str, JsonValue],
    *,
    path: Path | None = None,
) -> None:
    """Persist one failed operation, replacing older autosaves for the same row."""
    queue_path = path if path is not None else OFFLINE_QUEUE_PATH
    with _QUEUE_LOCK:
        operations = load_operations(queue_path)
        item: QueueItem = {"operation": operation, "payload": payload}
        row_id = payload.get("id")
        if operation == "upsert_assessment_session" and isinstance(row_id, str):
            retained: list[QueueItem] = []
            for queued in operations:
                queued_payload = queued.get("payload")
                same_session = (
                    queued.get("operation") == operation
                    and isinstance(queued_payload, dict)
                    and queued_payload.get("id") == row_id
                )
                if not same_session:
                    retained.append(queued)
            operations = retained
        operations.append(item)
        _write_operations(operations, queue_path)


def replace_operations(operations: list[QueueItem], *, path: Path | None = None) -> None:
    """Replace the queue after a retry pass."""
    queue_path = path if path is not None else OFFLINE_QUEUE_PATH
    with _QUEUE_LOCK:
        _write_operations(operations, queue_path)


def queued_session_payloads(path: Path | None = None) -> list[dict[str, JsonValue]]:
    """Return pending session rows so offline history remains immediately visible."""
    payloads: list[dict[str, JsonValue]] = []
    for item in load_operations(path):
        if item.get("operation") != "upsert_assessment_session":
            continue
        payload = item.get("payload")
        if isinstance(payload, dict):
            payloads.append(payload)
    return payloads


def _write_operations(operations: list[QueueItem], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not operations:
        path.unlink(missing_ok=True)
        return
    path.write_text(json.dumps(operations, indent=2, sort_keys=True) + "\n", encoding="utf-8")
