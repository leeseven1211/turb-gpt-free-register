"""原生执行调度查询与下一执行代际的选择。"""
from __future__ import annotations
from sqlalchemy import func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from core.storage.orm import runtime_access as entities
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task, OperationEvent as Event

import uuid
from contextlib import nullcontext
from typing import Any, Iterable
from core.storage import records as record_store
from core.operations import run_log as task_run_log
from core.storage.operations import common as _common
from core.storage.operations import schema as _schema
from core.storage.operations.runtime_terminal_evidence import _finish_deactivated_before_execution

def get_run(run_id: int) -> dict | None:
    _schema.init_operation_schema()
    with _common._connect() as conn, conn.cursor() as cur:
        entity_row = entities.first(conn, select(*entities.columns(Run), Task.task_type, Task.email_snapshot,
            Task.trigger, Task.parent_task_id).join(Task, Task.id == Run.task_id).where(Run.id == int(run_id)))
        raw = entity_row
        result = _common._row(dict(raw)) if raw else None
        if result is not None:
            _common._attach_admission_wait([result], conn=conn, run_rows=True)
        return result


def active_run_for_account(account_id: int, resource_family: str = "openai_interactive", *, conn=None) -> dict | None:
    _schema.init_operation_schema()
    with (_common._connect() if conn is None else nullcontext(conn)) as conn, conn.cursor() as cur:
        entity_row = entities.first(conn, select(*entities.columns(Run), Task.email_snapshot, Task.task_type).join(
            Task, Task.id == Run.task_id).where(Run.account_id == int(account_id), Run.resource_family == str(resource_family),
            Run.status.in_(['queued', 'running', 'cancelling', 'settling', 'stopping'])).order_by(Run.id.desc()).limit(1))
        raw = entity_row
        return _common._row(dict(raw)) if raw else None


def list_queued_runs(*, limit: int = 500) -> list[dict]:
    _schema.init_operation_schema()
    with _common._connect() as conn, conn.cursor() as cur:
        entity_rows = entities.rows(conn, select(*entities.columns(Run), Task.email_snapshot, Task.task_type).join(
            Task, Task.id == Run.task_id).where(Run.source_system == 'native_operations', Run.status == 'queued',
            Run.cancel_requested_at.is_(None), or_(Run.next_attempt_at.is_(None), Run.next_attempt_at <= func.now()),
        ).order_by(Run.created_at, Run.id).limit(max(1, min(5000, int(limit or 500)))))
        return [_common._row(dict(row)) or {} for row in entity_rows]


def list_dispatchable_runs(
    *,
    limit: int = 500,
    task_types: Iterable[str] | None = None,
    source_systems: Iterable[str] | None = None,
) -> list[dict]:
    """List current queued runs for gateway-registered task handlers.

    Unlike the historical Codex-only query, this is task-type based and only
    applies an optional source allowlist supplied by the gateway. A
    compatibility projection can therefore be migrated one task type at a
    time, while unregistered types remain durable but are not accidentally
    executed by this dispatcher.
    """
    _schema.init_operation_schema()
    values = [str(item).strip() for item in (task_types or ()) if str(item).strip()]
    source_values = (
        [str(item).strip() for item in source_systems if str(item).strip()]
        if source_systems is not None else None
    )
    if source_values is not None and not source_values:
        return []
    clauses = [
        "r.status='queued'",
        "r.cancel_requested_at IS NULL",
        "(r.next_attempt_at IS NULL OR r.next_attempt_at <= now())",
        "t.last_run_id=r.id",
    ]
    params: list[Any] = []
    if values:
        clauses.append("t.task_type = ANY(%s)")
        params.append(values)
    if source_values is not None:
        clauses.append("t.source_system = ANY(%s)")
        params.append(source_values)
    scan_limit = max(1, min(5000, int(limit or 500)))
    base_query = f"""
        SELECT r.*, t.email_snapshot, t.task_type, t.source_system
        FROM {_common._table('operation_runs')} r
        JOIN {_common._table('operation_tasks')} t ON t.id=r.task_id
        WHERE {' AND '.join(clauses)}
    """
    # 同级候选按本次进入就绪队列的时间排序，刚退回的旧任务应让已等待的任务先走。
    with _common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            WITH cursor_state AS (
                SELECT batches FROM {_common._table('operation_execution_dispatch_cursor')} WHERE id=1
            ), candidates AS ({base_query}), ranked AS (
                SELECT candidates.*, ROW_NUMBER() OVER (
                    PARTITION BY task_type, COALESCE(batch_id,0)
                    ORDER BY COALESCE(next_attempt_at, created_at), created_at, id
                ) AS dispatch_position
                FROM candidates
            ), type_ranked AS (
                SELECT ranked.*, ROW_NUMBER() OVER (
                    PARTITION BY task_type
                    ORDER BY dispatch_position,
                        ((CASE WHEN batch_id IS NULL THEN '' ELSE 'operation:' || batch_id::text END)
                            > COALESCE((SELECT batches->>ranked.task_type FROM cursor_state),'')) DESC,
                        CASE WHEN batch_id IS NULL THEN '' ELSE 'operation:' || batch_id::text END, created_at, id
                ) AS type_position FROM ranked
            )
            SELECT * FROM type_ranked
            ORDER BY type_position, dispatch_position,
                COALESCE(next_attempt_at, created_at), created_at, id
            LIMIT %s
            """,
            (*params, scan_limit),
        )
        return [_common._row(dict(row)) or {} for row in cur.fetchall()]


def claim_next_queued_run(
    *,
    execution_id: str,
    worker_pid: int,
    source_systems: Iterable[str] | None = None,
    task_types: Iterable[str] | None = None,
) -> dict | None:
    """Atomically claim the oldest durable queue row across workers.

    The row lock is held only for the state transition and event insert.  The
    actual account lease is still acquired by the executor immediately before
    remote work, so a queue claim never reserves an account while waiting for a
    thread-pool slot.
    """
    _schema.init_operation_schema()
    blocked_before_execution = False
    result: dict | None = None
    with _common._connect() as conn, conn.cursor() as cur:
        clauses = [
            "r.status='queued'",
            "NOT (r.data ? 'bulk_target_round_id')",
            "r.cancel_requested_at IS NULL",
            "(r.next_attempt_at IS NULL OR r.next_attempt_at <= now())",
        ]
        params: list[Any] = []
        sources = [str(item).strip() for item in (source_systems or ()) if str(item).strip()]
        types = [str(item).strip() for item in (task_types or ()) if str(item).strip()]
        if source_systems is None:
            clauses.append("r.source_system='native_operations'")
        elif not sources:
            return None
        else:
            clauses.append("t.source_system = ANY(%s)")
            params.append(sources)
        if task_types is not None:
            if not types:
                return None
            clauses.append("t.task_type = ANY(%s)")
            params.append(types)
        cur.execute(
            f"""
            SELECT r.id
            FROM {_common._table('operation_runs')} r
            JOIN {_common._table('operation_tasks')} t ON t.id=r.task_id
            WHERE {' AND '.join(clauses)}
            ORDER BY r.created_at, r.id
            FOR UPDATE OF r SKIP LOCKED
            LIMIT 1
            """,
            tuple(params),
        )
        selected = cur.fetchone()
        if not selected:
            return None
        run_id = int(selected["id"])
        entity_row = entities.first(conn, select(*entities.columns(Run)).where(Run.id == run_id).with_for_update())
        run_meta = entity_row
        if not run_meta:
            return None
        account = (
            record_store.get_row(
                record_store.ACCOUNTS,
                int(run_meta.get("account_id") or 0),
                conn=conn,
                for_update=True,
            )
            if run_meta and run_meta.get("account_id") else None
        )
        if _common._account_is_deactivated(account):
            entities.change(conn, update(Run).where(Run.id == run_id, Run.status == 'queued').values(
                status='settling', execution_id=str(execution_id), worker_pid=int(worker_pid), next_attempt_at=None,
                started_at=func.coalesce(Run.started_at, func.now()), heartbeat_at=func.now(), progress_stage='preflight'))
            entities.change(conn, update(Task).where(Task.id == int(run_meta["task_id"])).values(
                status='settling', current_stage='preflight', updated_at=func.now()))
            blocked_before_execution = True
        else:
            entity_row = entities.first(conn, update(Run).where(Run.id == run_id, Run.status == 'queued',
                Run.cancel_requested_at.is_(None), or_(Run.next_attempt_at.is_(None), Run.next_attempt_at <= func.now()),
            ).values(status='running', execution_id=str(execution_id), worker_pid=int(worker_pid), next_attempt_at=None,
                started_at=func.coalesce(Run.started_at, func.now()), heartbeat_at=func.now(), progress_stage='preflight',
            ).returning(*entities.columns(Run)))
            raw = entity_row
            if not raw:
                return None
            run = dict(raw)
        if blocked_before_execution:
            result = None
        else:
            entities.change(conn, update(Task).where(Task.id == int(run["task_id"])).values(
                status='running', current_stage='preflight', updated_at=func.now()))
            event_uuid = uuid.uuid4().hex
            entities.change(conn, insert(Event).values(event_uuid=event_uuid, task_id=int(run["task_id"]), run_id=run_id,
                source_system=str(run.get("source_system") or "native_operations"), source_id=event_uuid,
                level='INFO', stage='queued', event_type='run.running', message='任务开始执行', detail={}))
            entity_row = entities.first(conn, select(*entities.columns(Run), Task.task_type, Task.email_snapshot,
                Task.trigger, Task.parent_task_id).join(Task, Task.id == Run.task_id).where(Run.id == run_id))
            result = _common._row(dict(entity_row)) or {}
    if blocked_before_execution:
        _finish_deactivated_before_execution(run_id, execution_id=str(execution_id))
        return None
    if not result:
        return None
    task_run_log.append(
        result.get("log_file"), level="INFO", message="任务开始执行",
        task_id=int(result["task_id"]), run_id=run_id, stage="queued", event_type="run.running",
    )
    return result
