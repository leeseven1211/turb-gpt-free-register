"""调度周期标记的持久化及并发控制。"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime

from core.storage import postgres as postgres_store

_COLLECTION = "scheduler_state"


def _task_key(task: str) -> str:
    key = str(task)
    if not key:
        raise ValueError("scheduler_task_required")
    return key


def _lock_key(task: str) -> int:
    namespace = json.dumps(
        ["turb.scheduler_state.v1", postgres_store.schema_name(), task],
        ensure_ascii=False, separators=(",", ":"),
    )
    return int.from_bytes(hashlib.sha256(namespace.encode()).digest()[:8], "big", signed=True)


def _read_entry(cur, task: str) -> dict:
    cur.execute(
        f"SELECT payload -> %s, jsonb_typeof(payload) "
        f"FROM {postgres_store.qualified('app_collections')} WHERE name = %s",
        (task, _COLLECTION),
    )
    row = cur.fetchone()
    if row is None:
        return {}
    if row[1] != "object":
        raise ValueError("scheduler_state_invalid")
    entry = row[0]
    if entry is None:
        return {}
    if not isinstance(entry, dict):
        raise ValueError("scheduler_entry_invalid")
    return dict(entry)


def last_run_at(task: str) -> datetime | None:
    task = _task_key(task)
    from core.storage.task_query_context import readonly_task_query

    if not readonly_task_query():
        postgres_store.ensure_schema()
    # No collection cache: a reset/mark in another process must be visible.
    with postgres_store.connect() as conn, conn.cursor() as cur:
        entry = _read_entry(cur, task)
    raw = str(entry.get("last_run_at") or "").strip()
    return datetime.fromisoformat(raw) if raw else None


def mark_ran(task: str) -> None:
    task = _task_key(task)
    postgres_store.ensure_schema()
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(%s)", (_lock_key(task),))
        entry = _read_entry(cur, task)
        entry["last_run_at"] = datetime.now().isoformat(timespec="seconds")
        entry["run_count"] = int(entry.get("run_count") or 0) + 1
        cur.execute(
            f"INSERT INTO {postgres_store.qualified('app_collections')}(name, payload) "
            "VALUES (%s, '{}'::jsonb) ON CONFLICT (name) DO NOTHING",
            (_COLLECTION,),
        )
        # SQL reads the current row after any row-lock wait, preserving another
        # task's write. Never serialize and replace the whole collection here.
        cur.execute(
            f"UPDATE {postgres_store.qualified('app_collections')} "
            "SET payload = jsonb_set(payload, %s::text[], %s::jsonb, true), updated_at = now() "
            "WHERE name = %s",
            ([task], json.dumps(entry, ensure_ascii=False), _COLLECTION),
        )


def reset(task: str) -> None:
    task = _task_key(task)
    postgres_store.ensure_schema()
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(%s)", (_lock_key(task),))
        # Invalid storage is an error, never an implicit destructive reset.
        _read_entry(cur, task)
        cur.execute(
            f"UPDATE {postgres_store.qualified('app_collections')} "
            "SET payload = payload - %s, updated_at = now() WHERE name = %s",
            (task, _COLLECTION),
        )
