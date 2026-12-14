"""Durable cache-key acceptance; file leases stay with the execution handler."""
from __future__ import annotations

from contextlib import nullcontext
import re

from core.storage.orm.array_predicates import array_member
from core.storage import records
from core.storage.operations import common, schema
from sqlalchemy import select
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task
from core.storage.orm.operation_commands import first, rows
from core.storage.operations.submission import SubmissionWork

_KEY = re.compile(r"^[0-9a-f]{64}$")
_ACTIVE = "'queued','running','cancelling','settling','stopping','waiting'"


def _key(value):
    if not isinstance(value, str) or not _KEY.fullmatch(value):
        raise ValueError("invalid_sentinel_cache_key")
    return value


def active_check(cache_key, *, conn=None):
    cache_key = _key(cache_key)
    if conn is None:
        schema.init_operation_schema()
    with (nullcontext(conn) if conn is not None else common._connect()) as active, active.cursor() as cur:
        # Filter the Run state, not a potentially lagging Task projection.
        # Read any active run for this cache, including a queued explicit retry.
        return first(active, select(Run.task_id, Run.id.label("run_id"), Run.status).join(Task, Task.id == Run.task_id).where(
            Task.task_type == "sentinel_maintenance_check", Run.data["cache_key"].astext == cache_key,
            Run.status.in_(("queued", "running", "cancelling", "settling", "stopping", "waiting")),
        ).order_by(Run.id.desc()).limit(1))


def request_check(cache_key, *, create):
    """Serialize one explicit acceptance per trusted cache; no new run on replay."""
    cache_key = _key(cache_key)
    schema.init_operation_schema()
    with common._connect() as conn:
        records.advisory_xact_lock(conn, "sentinel-maintenance:" + cache_key)
        previous = active_check(cache_key, conn=conn)
        if previous is not None:
            return {"accepted": True, "reused": True, **previous}
        work = SubmissionWork(conn)
        try:
            result = create(work)
            if not result.get("accepted") or not result.get("task_id") or not result.get("run_id"):
                raise RuntimeError("sentinel_request_not_accepted")
            return result
        finally:
            work._invalidate()


def active_checks_many(conn, cache_keys: list[str]) -> dict[str, dict]:
    cache = Run.data["cache_key"].astext
    selected = rows(conn, select(Run.task_id, Run.id.label("run_id"), Run.status, cache.label("cache_key")).join(
        Task, Task.id == Run.task_id,
    ).where(Task.task_type == "sentinel_maintenance_check", array_member(cache, cache_keys),
            Run.status.in_(common._ACTIVE_RUN_STATUSES)).distinct(cache).order_by(cache, Run.id.desc()))
    return {row["cache_key"]: row for row in selected}
