"""原生执行调度查询与下一执行代际的选择。"""
from __future__ import annotations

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
        cur.execute(
            f"""
            SELECT r.*, t.task_type, t.email_snapshot, t.trigger, t.parent_task_id
            FROM {_common._table('operation_runs')} r
            JOIN {_common._table('operation_tasks')} t ON t.id=r.task_id
            WHERE r.id=%s
            """,
            (int(run_id),),
        )
        raw = cur.fetchone()
        result = _common._row(dict(raw)) if raw else None
        if result is not None:
            _common._attach_admission_wait([result], conn=conn, run_rows=True)
        return result


def active_run_for_account(account_id: int, resource_family: str = "openai_interactive", *, conn=None) -> dict | None:
    _schema.init_operation_schema()
    with (_common._connect() if conn is None else nullcontext(conn)) as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT r.*, t.email_snapshot, t.task_type
            FROM {_common._table('operation_runs')} r
            JOIN {_common._table('operation_tasks')} t ON t.id=r.task_id
            WHERE r.account_id=%s AND r.resource_family=%s
              AND r.status IN ('queued', 'running', 'cancelling', 'settling', 'stopping')
            ORDER BY r.id DESC LIMIT 1
            """,
            (int(account_id), str(resource_family)),
        )
        raw = cur.fetchone()
        return _common._row(dict(raw)) if raw else None


def list_queued_runs(*, limit: int = 500) -> list[dict]:
    _schema.init_operation_schema()
    with _common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT r.*, t.email_snapshot, t.task_type
            FROM {_common._table('operation_runs')} r
            JOIN {_common._table('operation_tasks')} t ON t.id=r.task_id
            WHERE r.source_system='native_operations' AND r.status='queued'
              AND r.cancel_requested_at IS NULL
              AND (r.next_attempt_at IS NULL OR r.next_attempt_at <= now())
            ORDER BY r.created_at, r.id LIMIT %s
            """,
            (max(1, min(5000, int(limit or 500))),),
        )
        return [_common._row(dict(row)) or {} for row in cur.fetchall()]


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
        cur.execute(
            f"SELECT * FROM {_common._table('operation_runs')} WHERE id=%s FOR UPDATE",
            (run_id,),
        )
        run_meta = cur.fetchone()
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
            cur.execute(
                f"""
                UPDATE {_common._table('operation_runs')}
                SET status='settling', execution_id=%s, worker_pid=%s,
                    next_attempt_at=NULL,
                    started_at=COALESCE(started_at, now()), heartbeat_at=now(),
                    progress_stage='preflight'
                WHERE id=%s AND status='queued'
                """,
                (str(execution_id), int(worker_pid), run_id),
            )
            cur.execute(
                f"""
                UPDATE {_common._table('operation_tasks')}
                SET status='settling', current_stage='preflight', updated_at=now()
                WHERE id=%s
                """,
                (int(run_meta["task_id"]),),
            )
            blocked_before_execution = True
        else:
            cur.execute(
                f"""
                UPDATE {_common._table('operation_runs')}
                SET status='running', execution_id=%s, worker_pid=%s,
                    next_attempt_at=NULL,
                    started_at=COALESCE(started_at, now()), heartbeat_at=now(),
                    progress_stage='preflight'
                WHERE id=%s AND status='queued' AND cancel_requested_at IS NULL
                  AND (next_attempt_at IS NULL OR next_attempt_at <= now())
                RETURNING *
                """,
                (str(execution_id), int(worker_pid), run_id),
            )
            raw = cur.fetchone()
            if not raw:
                return None
            run = dict(raw)
        if blocked_before_execution:
            result = None
        else:
            cur.execute(
                f"""
                UPDATE {_common._table('operation_tasks')}
                SET status='running', current_stage='preflight', updated_at=now()
                WHERE id=%s
                """,
                (int(run["task_id"]),),
            )
            event_uuid = uuid.uuid4().hex
            cur.execute(
                f"""
                INSERT INTO {_common._table('operation_events')} (
                    event_uuid, task_id, run_id, source_system, source_id,
                    level, stage, event_type, message, detail
                ) VALUES (%s,%s,%s,%s,%s,'INFO','queued',
                          'run.running','任务开始执行','{{}}'::jsonb)
                """,
                (
                    event_uuid, int(run["task_id"]), run_id,
                    str(run.get("source_system") or "native_operations"), event_uuid,
                ),
            )
            cur.execute(
                f"""
                SELECT r.*, t.task_type, t.email_snapshot, t.trigger, t.parent_task_id
                FROM {_common._table('operation_runs')} r
                JOIN {_common._table('operation_tasks')} t ON t.id=r.task_id
                WHERE r.id=%s
                """,
                (run_id,),
            )
            result = _common._row(dict(cur.fetchone())) or {}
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
