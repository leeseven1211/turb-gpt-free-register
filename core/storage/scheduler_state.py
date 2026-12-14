"""调度周期标记的持久化及并发控制。"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime

from core.storage import postgres as postgres_store
from sqlalchemy import Text, bindparam, func, select, update
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, insert
from core.storage.orm.runtime_entities import AppCollection
from core.storage.orm.session import orm_session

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


def _read_entry(conn, task: str) -> dict:
    with orm_session(conn) as session:
        row = session.execute(select(AppCollection.payload[task],
            func.jsonb_typeof(AppCollection.payload)).where(AppCollection.name == _COLLECTION)).first()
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
    with postgres_store.connect() as conn:
        entry = _read_entry(conn, task)
    raw = str(entry.get("last_run_at") or "").strip()
    return datetime.fromisoformat(raw) if raw else None


def mark_ran(task: str) -> None:
    task = _task_key(task)
    postgres_store.ensure_schema()
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(%s)", (_lock_key(task),))
        entry = _read_entry(conn, task)
        entry["last_run_at"] = datetime.now().isoformat(timespec="seconds")
        entry["run_count"] = int(entry.get("run_count") or 0) + 1
        with orm_session(conn) as session:
            session.execute(insert(AppCollection).values(name=_COLLECTION, payload={}).on_conflict_do_nothing())
            # 数据库端合并，行锁等待后仍保留其他任务已经提交的键。
            session.execute(update(AppCollection).where(AppCollection.name == _COLLECTION).values(
                payload=func.jsonb_set(AppCollection.payload,
                    bindparam('path', [task], type_=ARRAY(Text)),
                    bindparam('entry', entry, type_=JSONB), True), updated_at=func.now(),
            ))



def reset(task: str) -> None:
    task = _task_key(task)
    postgres_store.ensure_schema()
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(%s)", (_lock_key(task),))
        # Invalid storage is an error, never an implicit destructive reset.
        _read_entry(conn, task)
        with orm_session(conn) as session:
            session.execute(update(AppCollection).where(AppCollection.name == _COLLECTION).values(
                payload=AppCollection.payload.op('-')(bindparam('task', task, type_=Text)),
                updated_at=func.now(),
            ))
