"""注册 Run 与作业的启动恢复和滞留结算。"""

from __future__ import annotations

import uuid
from typing import Any, Iterable

from core.storage import registration


def recover_interrupted_runs(
    *,
    excluded_account_ids: Iterable[int] | None = None,
    excluded_source_ids: Iterable[str | int] | None = None,
) -> int:
    """Close queued/running registration runs left by a crashed worker.

    Recovery only changes statuses and appends facts; it never deletes attempts,
    runs, events, or legacy jobs.  During the operation migration the caller may
    provide row-level fences for durable runs that are still active.  An account
    fence is resolved through the owning RegistrationAttempt, while a source
    fence covers both the compatibility job id and the RegistrationRun id.
    """
    registration.init()
    recovered = 0
    excluded_accounts = sorted({int(item) for item in (excluded_account_ids or ())})
    excluded_sources = sorted({str(item).strip() for item in (excluded_source_ids or ()) if str(item).strip()})
    where_parts = ["rr.status IN ('queued','running')"]
    where_params: list[Any] = []
    if excluded_accounts:
        where_parts.append("(a.account_id IS NULL OR a.account_id <> ALL(%s))")
        where_params.append(excluded_accounts)
    if excluded_sources:
        where_parts.extend(("rr.id::text <> ALL(%s)", "COALESCE(rr.job_id::text, '') <> ALL(%s)"))
        where_params.extend((excluded_sources, excluded_sources))
    from core.storage.operations.permits import active_execution_ids, admission_transaction

    with admission_transaction() as conn, conn.cursor() as cur:
        active_executions = sorted(active_execution_ids(conn=conn))
        if active_executions:
            where_parts.append("COALESCE(rr.execution_id, '') <> ALL(%s)")
            where_params.append(active_executions)
        cur.execute(
            f"""
            SELECT rr.*
            FROM {registration._table('registration_runs')} rr
            JOIN {registration._table('registration_attempts')} a ON a.id=rr.attempt_id
            WHERE {' AND '.join(where_parts)}
            ORDER BY rr.id
            FOR UPDATE OF rr
            """,
            tuple(where_params),
        )
        rows = cur.fetchall()
        for run in rows:
            completed = registration._now()
            cur.execute(
                f"""
                UPDATE {registration._table('registration_runs')}
                SET status='interrupted', completed_at=%s,
                    error_code='worker_interrupted',
                    error_message='执行进程中断，等待同一 Attempt 恢复', heartbeat_at=%s
                WHERE id=%s
                """,
                (completed, completed, int(run["id"])),
            )
            cur.execute(
                f"UPDATE {registration._table('registration_attempts')} SET active_execution_id=NULL, updated_at=%s WHERE id=%s",
                (completed, int(run["attempt_id"])),
            )
            registration._insert_event(
                cur, attempt_id=int(run["attempt_id"]), run_id=int(run["id"]),
                job_id=run.get("job_id"), checkpoint="manual_reconcile", event_type="run_interrupted",
                level="WARNING", message="执行进程中断，等待同一 Attempt 恢复",
                detail={"run_id": int(run["id"])}, execution_id=run.get("execution_id"),
                event_uuid=str(uuid.uuid5(uuid.NAMESPACE_URL, f"turb-registration-interrupted:{run['id']}")),
            )
            recovered += 1
    return recovered



def recover_stale_runs(*, stale_seconds: int = 180) -> int:
    """收口心跳超时的 running Run：进程被杀后不会自行写终态。"""
    registration.init()
    with registration._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            UPDATE {registration._table('registration_runs')} rr
            SET status='interrupted', completed_at=%s,
                error_code='worker_interrupted',
                error_message='执行进程中断，等待同一 Attempt 恢复'
            WHERE rr.status='running'
              AND COALESCE(rr.heartbeat_at, rr.started_at, rr.created_at) < now() - make_interval(secs => %s)
            RETURNING rr.id, rr.attempt_id
            """,
            (registration._now(), int(max(30, stale_seconds))),
        )
        rows = cur.fetchall()
        try:
            items = [(int(row[0]), int(row[1])) for row in rows]
        except (KeyError, TypeError, IndexError):
            items = [(int(row["id"]), int(row["attempt_id"])) for row in rows]
        for _run_id, attempt_id in items:
            cur.execute(
                f"UPDATE {registration._table('registration_attempts')} SET active_execution_id=NULL, updated_at=%s WHERE id=%s",
                (registration._now(), attempt_id),
            )
    return len(items)



def close_stuck_running_jobs(*, stale_seconds: int = 900, limit: int = 50) -> int:
    """收口长时间没有任何进展的 running 任务（HTTP 卡死等）。

    阈值远高于正常等码窗口（300s），避免误杀；只是最后的安全网。
    """
    registration.init()
    from core.storage.registration import jobs_repository

    with registration._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT j.id
            FROM {registration._table('registration_jobs')} j
            WHERE j.status = 'running'
              AND COALESCE(
                    (j.data->>'progress_updated_at')::timestamptz,
                    (j.data->>'started_at')::timestamptz,
                    (j.data->>'created_at')::timestamptz
                  ) < now() - make_interval(secs => %s)
            ORDER BY j.id
            LIMIT %s
            """,
            (int(max(300, stale_seconds)), max(1, int(limit))),
        )
        rows = cur.fetchall()
        try:
            job_ids = [int(row[0]) for row in rows]
        except (KeyError, TypeError):
            job_ids = [int(row["id"]) for row in rows]
    closed = 0
    for job_id in job_ids:
        if jobs_repository.transition_job_status(
            job_id, ("running",), "failed",
            error="worker_stuck: 执行超过 15 分钟无进展，已终止",
            completed_at=registration._now().isoformat(timespec="seconds"),
        ):
            jobs_repository.update_job(job_id, error="worker_stuck: 执行超过 15 分钟无进展，已终止")
            closed += 1
    return closed



def close_jobs_for_interrupted_runs(*, limit: int = 200) -> int:
    """把仍有 interrupted Run 但旧任务行仍 running 的记录收口为失败。

    崩溃恢复只关闭 Run/Attempt；旧任务行若不一起收口，前端会永远显示“运行中”。
    """
    registration.init()
    from core.storage.registration import jobs_repository

    with registration._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT DISTINCT rr.job_id
            FROM {registration._table('registration_runs')} rr
            JOIN {registration._table('registration_jobs')} j ON j.id = rr.job_id
            WHERE rr.status = 'interrupted'
              AND rr.job_id IS NOT NULL
              AND j.status IN ('queued', 'running')
            ORDER BY rr.job_id
            LIMIT %s
            """,
            (max(1, int(limit)),),
        )
        rows = cur.fetchall()
        try:
            job_ids = [int(row[0]) for row in rows]
        except (KeyError, TypeError):
            job_ids = [int(row["job_id"]) for row in rows]
    closed = 0
    for job_id in job_ids:
        if jobs_repository.transition_job_status(
            job_id, ("queued", "running"), "failed",
            error="worker_interrupted: 执行进程中断，未写入终态",
            completed_at=registration._now().isoformat(timespec="seconds"),
        ):
            jobs_repository.update_job(
                job_id, error="worker_interrupted: 执行进程中断，未写入终态",
            )
            closed += 1
    return closed
