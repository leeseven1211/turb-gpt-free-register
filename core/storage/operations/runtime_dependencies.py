"""任务依赖登记、领取和回执。"""
from __future__ import annotations

import logging
from contextlib import nullcontext
from core.bulk_operations import execution as bulk_execution
from core.storage.operations import common as _common
from core.storage.operations import schema as _schema


logger = logging.getLogger('core.storage.operation')


def register_task_dependency(
    *,
    parent_source_system: str,
    parent_source_id: str,
    child_source_system: str,
    child_source_id: str,
    dependency_type: str,
    payload: dict | None = None,
    expected_parent_run_id: int | None = None,
) -> dict:
    """Persist a parent/child handoff without coupling two ID namespaces.

    During the migration window a completion coordinator may still be a
    legacy ``account_action_tasks`` row while its Codex child is a native
    operation.  The dependency table is intentionally source-keyed instead
    of using a misleading cross-table foreign key.  Repeating the registration
    is idempotent and never resets an already-ready/completed child.
    """
    _schema.init_operation_schema()
    parent_system = _common._text(parent_source_system, 120)
    parent_id = _common._text(parent_source_id, 240)
    child_system = _common._text(child_source_system, 120)
    child_id = _common._text(child_source_id, 240)
    dependency = _common._text(dependency_type, 120)
    with _common._connect() as conn, conn.cursor() as cur, bulk_execution.dependency_update(conn, payload=payload):
        if expected_parent_run_id is not None:
            # Existing source ids can be synthetic; the original Run is the
            # unambiguous native parent identity and same-transaction CAS.
            cur.execute(f'''SELECT task.last_run_id,task.source_system,task.source_id,task.id
                FROM {_common._table('operation_tasks')} task
                JOIN {_common._table('operation_runs')} run ON run.task_id=task.id
                WHERE run.id=%s FOR UPDATE OF task''',(int(expected_parent_run_id),))
            parent=cur.fetchone()
            matches_source=(parent and str(parent['source_system'])==parent_system
                and (str(parent['source_id'])==parent_id or str(parent['id'])==parent_id))
            if (not matches_source or int(parent.get('last_run_id') or 0)!=int(expected_parent_run_id)):
                return {'status':'superseded','dependency_stale':True,
                        'expected_parent_run_id':int(expected_parent_run_id)}
        cur.execute(
            f"""
            INSERT INTO {_common._table('operation_task_dependencies')} (
                parent_source_system, parent_source_id, child_source_system,
                child_source_id, dependency_type, payload
            ) VALUES (%s,%s,%s,%s,%s,%s::jsonb)
            ON CONFLICT (
                parent_source_system, parent_source_id, child_source_system,
                child_source_id, dependency_type
            ) DO UPDATE SET
                payload=EXCLUDED.payload,
                updated_at=now()
            RETURNING *
            """,
            (parent_system, parent_id, child_system, child_id, dependency, _common._json(payload or {})),
        )
        row = dict(cur.fetchone())
        # A fast child can reach a terminal state before the parent finishes
        # recording this handoff. Resolve that race at registration time so a
        # completed child never leaves a permanent ``waiting`` dependency.
        child = None
        try:
            child_number = int(child_id)
        except (TypeError, ValueError):
            child_number = None
        if child_system in {"native_operations", "webui_runtime"} and child_number is not None:
            cur.execute(
                f"""
                SELECT t.status AS task_status, r.status AS run_status,
                       r.result_summary
                FROM {_common._table('operation_tasks')} t
                LEFT JOIN {_common._table('operation_runs')} r ON r.id=t.last_run_id
                WHERE t.id=%s AND t.source_system=%s
                """,
                (child_number, child_system),
            )
            child = cur.fetchone()
        elif child_system == "account_action_tasks" and child_number is not None:
            cur.execute(
                f"SELECT status, result_summary FROM {_common._table('account_action_tasks')} WHERE id=%s",
                (child_number,),
            )
            child = cur.fetchone()
        else:
            cur.execute(
                f"""
                SELECT t.status AS task_status, r.status AS run_status,
                       r.result_summary
                FROM {_common._table('operation_tasks')} t
                LEFT JOIN {_common._table('operation_runs')} r ON r.id=t.last_run_id
                WHERE t.source_system=%s AND t.source_id=%s
                """,
                (child_system, child_id),
            )
            child = cur.fetchone()
        if child:
            child_status = _common._status(child.get("run_status") or child.get("task_status") or child.get("status"))
            if child_status in _common._TERMINAL_STATUSES and str(row.get("status") or "") == "waiting":
                cur.execute(
                    f"""
                    UPDATE {_common._table('operation_task_dependencies')}
                    SET status='ready', child_status=%s, child_result=%s::jsonb,
                        ready_at=now(), next_attempt_at=NULL, updated_at=now()
                    WHERE id=%s AND status='waiting'
                    RETURNING *
                    """,
                    (
                        child_status,
                        _common._json(_common._decode(child.get("result_summary")) or {}),
                        int(row["id"]),
                    ),
                )
                row = dict(cur.fetchone() or row)
        return _common._row(row) or {}


def mark_task_dependency_ready(
    *,
    child_source_system: str,
    child_source_id: str,
    child_status: str,
    child_result: dict | None = None,
    conn=None,
) -> list[dict]:
    """Make all waiting parents recoverably ready after a child reaches a terminal state."""
    if conn is None:
        _schema.init_operation_schema()
    status_value = _common._status(child_status)
    if status_value not in _common._TERMINAL_STATUSES:
        return []
    with (_common._connect() if conn is None else nullcontext(conn)) as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            UPDATE {_common._table('operation_task_dependencies')}
            SET status='ready', child_status=%s, child_result=%s::jsonb,
                ready_at=now(), next_attempt_at=NULL, last_error=NULL, updated_at=now()
            WHERE status='waiting' AND child_source_system=%s AND child_source_id=%s
            RETURNING *
            """,
            (
                status_value, _common._json(child_result or {}), _common._text(child_source_system, 120),
                _common._text(child_source_id, 240),
            ),
        )
        return [_common._row(dict(row)) or {} for row in cur.fetchall()]


def list_ready_task_dependencies(*, limit: int = 100, initialize: bool = True) -> list[dict]:
    """Read ready handoffs; callers claim them with :func:`claim_task_dependency`."""
    if initialize:
        _schema.init_operation_schema()
    with _common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT * FROM {_common._table('operation_task_dependencies')}
            WHERE status='ready'
              AND (next_attempt_at IS NULL OR next_attempt_at <= now())
            ORDER BY next_attempt_at NULLS FIRST, ready_at NULLS FIRST, id
            LIMIT %s
            """,
            (max(1, min(5000, int(limit or 100))),),
        )
        return [_common._row(dict(row)) or {} for row in cur.fetchall()]


def claim_task_dependency(dependency_id: int, *, initialize: bool = True, conn=None) -> dict | None:
    """Atomically claim one ready handoff so restart/reconcile cannot double-run it."""
    if initialize and conn is None:
        _schema.init_operation_schema()
    with (_common._connect() if conn is None else nullcontext(conn)) as conn, conn.cursor() as cur, bulk_execution.dependency_update(conn, dependency_id=dependency_id):
        cur.execute(
            f"""
            UPDATE {_common._table('operation_task_dependencies')}
            SET status='ready', next_attempt_at=NULL, updated_at=now()
            WHERE status='running' AND updated_at < now() - interval '15 minutes'
              AND NOT EXISTS (SELECT 1 FROM {_common._permit_table()} p
                WHERE p.execution_key='operation_dependency:' || id::text AND p.released_at IS NULL)
            """
        )
        cur.execute(
            f"""
            UPDATE {_common._table('operation_task_dependencies')}
            SET status='running', attempts=attempts + 1, next_attempt_at=NULL, updated_at=now()
            WHERE id=%s AND status='ready'
              AND (next_attempt_at IS NULL OR next_attempt_at <= now())
            RETURNING *
            """,
            (int(dependency_id),),
        )
        row = cur.fetchone()
        return _common._row(dict(row)) if row else None


def complete_task_dependency(
    dependency_id: int,
    *,
    success: bool,
    error: str | None = None,
) -> bool:
    """Ack a claimed handoff; failed continuation remains retryable as ``ready``."""
    _schema.init_operation_schema()
    with _common._connect() as conn, conn.cursor() as cur, bulk_execution.dependency_update(conn, dependency_id=dependency_id):
        cur.execute(
            f"""
            UPDATE {_common._table('operation_task_dependencies')}
            SET status=%s, last_error=%s,
                completed_at=CASE WHEN %s THEN now() ELSE NULL END,
                next_attempt_at=CASE WHEN %s THEN NULL ELSE now() + interval '1 second' END,
                ready_at=CASE WHEN %s THEN ready_at ELSE COALESCE(ready_at, now()) END,
                updated_at=now()
            WHERE id=%s AND status='running'
            """,
            (
                "completed" if success else "ready", _common._text(error, 1200) or None,
                bool(success), bool(success), bool(success), int(dependency_id),
            ),
        )
        return cur.rowcount > 0


def _notify_parent_dependency_after_finish(result, status_value, dependency_result, run_id):
    """Run 终态提交后通知父依赖，失败由后台恢复。"""
    from core.storage.operations import runtime

    try:
        ready_dependencies = runtime.mark_task_dependency_ready(
            child_source_system=str(result.get("source_system") or "native_operations"),
            child_source_id=str(result["task_id"]),
            child_status=str(result.get("status") or status_value),
            child_result=dependency_result,
        )
        if ready_dependencies:
            from core.operations import task_gateway

            for dependency in ready_dependencies:
                task_gateway.notify_dependency_ready(dependency)
    except Exception:
        # A dependency projection is a follow-up; never turn a completed
        # remote operation into a failure merely because its wakeup failed.
        logger.exception("写入父任务依赖 ready 状态失败：run_id=%s", run_id)
