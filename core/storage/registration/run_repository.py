"""注册 Run 的创建、读取与终态写入。"""

from __future__ import annotations

import json
import logging
import uuid
from typing import Any
from core.storage import records as record_store

from core.storage import registration


def start_run(
    attempt_id: int,
    *,
    job_id: int | None = None,
    action_type: str = "registration",
    execution_id: str | None = None,
    worker_pid: int | None = None,
    data: dict | None = None,
    initial_status: str = "queued",
    started_at: Any = None,
    completed_at: Any = None,
    error_code: str | None = None,
    error_message: str | None = None,
    result_summary: dict | None = None,
    historical: bool = False,
) -> dict:
    """Start one execution for an existing Attempt; retries add a Run only."""
    status_value = str(initial_status or "queued").strip().lower()
    if status_value not in registration.RUN_STATUSES:
        raise ValueError(f"未知 RegistrationRun 初始状态: {initial_status!r}")
    if status_value in registration.TERMINAL_RUN_STATUSES and completed_at is None:
        completed_at = registration._now()
    registration.init()
    with registration._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id,email,email_snapshot FROM {registration._table('registration_attempts')} WHERE id=%s FOR UPDATE", (int(attempt_id),))
        identity = cur.fetchone()
        if identity is None:
            raise LookupError(f"注册 Attempt 不存在: {attempt_id}")
        if not historical and status_value in registration.ACTIVE_RUN_STATUSES:
            address = str((identity or {}).get('email') or (identity or {}).get('email_snapshot') or '').strip().lower()
            if address:
                # 与删除/退租串行，只阻止恢复已明确删除的素材，不改变认证步骤。
                record_store.advisory_xact_lock(conn, 'registered-account:' + address)
                from core.storage.email.deletion import pool_deleted
                if pool_deleted(address, conn=conn):
                    raise ValueError('local_email_deleted: 原邮箱已删除，不能继续注册')
        if job_id is not None:
            cur.execute(f"SELECT id, attempt_id FROM {registration._table('registration_jobs')} WHERE id=%s", (int(job_id),))
            job = cur.fetchone()
            if job is None:
                raise LookupError(f"注册任务不存在: {job_id}")
            if job["attempt_id"] is not None and int(job["attempt_id"]) != int(attempt_id):
                raise ValueError("registration_job 已关联其他 Attempt")
            cur.execute(f"UPDATE {registration._table('registration_jobs')} SET attempt_id=%s WHERE id=%s", (int(attempt_id), int(job_id)))
            cur.execute(f"SELECT * FROM {registration._table('registration_runs')} WHERE job_id=%s", (int(job_id),))
            existing_job_run = cur.fetchone()
            if existing_job_run:
                if historical and status_value in registration.TERMINAL_RUN_STATUSES:
                    # A previous backfill may have created a queued Run for a
                    # job that was already terminal.  Reconcile that one row
                    # in place so repeated --apply remains idempotent.
                    cur.execute(
                        f"""
                        UPDATE {registration._table('registration_runs')}
                        SET status=%s, started_at=COALESCE(started_at,%s), completed_at=COALESCE(%s,completed_at),
                            heartbeat_at=NULL, error_code=COALESCE(%s,error_code),
                            error_message=COALESCE(%s,error_message),
                            data=data || %s::jsonb
                        WHERE id=%s
                        RETURNING *
                        """,
                        (
                            status_value, started_at, completed_at, error_code, error_message,
                            registration._json({"legacy_job_status": str(initial_status or "")}), int(existing_job_run["id"]),
                        ),
                    )
                    return registration._row(cur.fetchone()) or {}
                if not historical and str(existing_job_run.get("status") or "") == "queued":
                    now = registration._now()
                    cur.execute(
                        f"""
                        UPDATE {registration._table('registration_runs')}
                           SET status='running', started_at=COALESCE(started_at,%s),
                               execution_id=COALESCE(%s,execution_id), worker_pid=COALESCE(%s,worker_pid),
                               heartbeat_at=%s
                         WHERE id=%s
                         RETURNING *
                        """,
                        (started_at or now, str(execution_id or "").strip() or None,
                         int(worker_pid) if worker_pid is not None else None, now, int(existing_job_run["id"])),
                    )
                    return registration._row(cur.fetchone()) or {}
                return registration._row(existing_job_run) or {}
        cur.execute(
            f"SELECT * FROM {registration._table('registration_runs')} WHERE attempt_id=%s AND status IN ('queued','running') ORDER BY run_no DESC LIMIT 1",
            (int(attempt_id),),
        )
        active = cur.fetchone()
        if active:
            if not historical:
                return registration._row(active) or {}
            if status_value in registration.ACTIVE_RUN_STATUSES:
                # Historical rows must each have a unique Run.  If two legacy
                # rows claim to be active under one Attempt, preserve both
                # histories and make the later one explicitly interrupted
                # rather than violating the one-active-Run invariant.
                status_value = "interrupted"
                completed_at = completed_at or registration._now()
                error_code = error_code or "legacy_active_run_conflict"
                error_message = error_message or "历史任务与同一 Attempt 的活动 Run 冲突"
            # A historical terminal row is a distinct execution.  Preserve its
            # terminal state and insert a new Run for this job.
        cur.execute(f"SELECT COALESCE(MAX(run_no),0)+1 AS n FROM {registration._table('registration_runs')} WHERE attempt_id=%s", (int(attempt_id),))
        run_no = int(cur.fetchone()["n"])
        now = registration._now()
        cur.execute(
            f"""
            INSERT INTO {registration._table('registration_runs')} (
                run_uuid, attempt_id, job_id, run_no, action_type, status,
                execution_id, worker_pid, heartbeat_at, started_at, completed_at,
                error_code, error_message, result_summary, created_at, data
            ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb)
            RETURNING *
            """,
            (str(uuid.uuid4()), int(attempt_id), int(job_id) if job_id is not None else None, run_no,
             str(action_type or "registration"), status_value, str(execution_id or "").strip() or None,
             int(worker_pid) if worker_pid is not None else None,
             now if status_value in registration.ACTIVE_RUN_STATUSES else None, started_at, completed_at,
             error_code, str(error_message or "")[:2000] or None, registration._json(result_summary or {}), now,
             registration._json(data or {})),
        )
        return registration._row(cur.fetchone()) or {}



def retry_run(attempt_id: int, **kwargs: Any) -> dict:
    return registration.start_run(attempt_id, **kwargs)



def list_runs(attempt_id: int, *, limit: int = 100) -> list[dict]:
    registration.init()
    with registration._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT * FROM {registration._table('registration_runs')} WHERE attempt_id=%s ORDER BY run_no DESC LIMIT %s",
            (int(attempt_id), max(1, int(limit))),
        )
        return [registration._row(item) for item in cur.fetchall()]



def get_run(run_id: int) -> dict | None:
    registration.init()
    with registration._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {registration._table('registration_runs')} WHERE id=%s", (int(run_id),))
        return registration._row(cur.fetchone())



def finish_run(
    run_id: int,
    *,
    status: str,
    error_code: str | None = None,
    error_message: str | None = None,
    result_summary: dict | None = None,
    standalone_diagnostic: dict | None = None,
) -> dict:
    value = str(status or "").strip().lower()
    if value not in registration.RUN_STATUSES:
        raise ValueError(f"未知 RegistrationRun 状态: {status!r}")
    registration.init()
    with registration._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {registration._table('registration_runs')} WHERE id=%s FOR UPDATE", (int(run_id),))
        run = cur.fetchone()
        if run is None:
            raise LookupError(f"RegistrationRun 不存在: {run_id}")
        completed = registration._now() if value in registration.TERMINAL_RUN_STATUSES else None
        diagnostic_data = "{}"
        if standalone_diagnostic is not None and run.get("job_id") is None and completed is not None:
            from core.operations.diagnostics import normalize_diagnostic, validate_observation

            try:
                source = (result_summary or {}).get("registration_diagnostic_source") or {}
                diagnostic = normalize_diagnostic(
                    context={"task_type": run["action_type"], "attempt_id": run["attempt_id"],
                             "execution_id": run.get("execution_id"), "status": value,
                             "completed_at": completed, "source_token": source.get("digest")},
                    observation=standalone_diagnostic, evidence=[], legacy={},
                )
                diagnostic_data = json.dumps(
                    {"standalone_diagnostic": validate_observation(diagnostic)}, ensure_ascii=False, allow_nan=False,
                )
            except Exception as exc:
                logging.getLogger(__name__).warning("独立注册终态诊断格式化失败：%s", type(exc).__name__)
        cur.execute(
            f"""
            UPDATE {registration._table('registration_runs')}
            SET status=%s, error_code=%s, error_message=%s, result_summary=%s::jsonb,
                completed_at=%s, duration_ms=CASE WHEN started_at IS NULL OR %s IS NULL THEN duration_ms
                    ELSE GREATEST(0, EXTRACT(EPOCH FROM (%s-started_at))*1000)::BIGINT END,
                heartbeat_at=%s, data=data || %s::jsonb
            WHERE id=%s
            RETURNING *
            """,
            (value, error_code, str(error_message or "")[:2000] or None, registration._json(result_summary or {}),
             completed, completed, completed, registration._now(), diagnostic_data, int(run_id)),
        )
        updated = registration._row(cur.fetchone()) or {}
        if value in registration.TERMINAL_RUN_STATUSES:
            execution_id = str(run.get("execution_id") or "").strip()
            if execution_id:
                cur.execute(
                    f"""
                    UPDATE {registration._table('registration_attempts')}
                       SET active_execution_id=NULL, updated_at=%s, heartbeat_at=%s
                     WHERE id=%s AND active_execution_id=%s
                    """,
                    (completed, completed, int(run["attempt_id"]), execution_id),
                )
        if value in {"request_unknown", "manual_reconcile"}:
            registration._insert_event(
                cur, attempt_id=int(run["attempt_id"]), run_id=int(run_id), job_id=run.get("job_id"),
                checkpoint="manual_reconcile", event_type=value, level="WARNING",
                message=error_message or value, detail=result_summary, execution_id=run.get("execution_id"), event_uuid=None,
            )
        return updated
