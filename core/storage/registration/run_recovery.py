"""注册 Run 与作业的启动恢复和滞留结算。"""

from __future__ import annotations

import uuid
from typing import Iterable

from core.storage import registration
from core.storage.orm.registration_entities import RegistrationFact as Attempt, RegistrationRun as Run
from core.storage.registration import orm_facts as orm
from core.storage.registration import recovery_orm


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
    from core.storage.operations.permits import active_execution_ids, admission_transaction

    with admission_transaction() as conn, conn.cursor() as cur:
        active_executions = sorted(active_execution_ids(conn=conn))
        rows = recovery_orm.interrupted_runs(
            cur, accounts=excluded_accounts, sources=excluded_sources, executions=active_executions,
        )
        for run in rows:
            completed = registration._now()
            orm.change(cur, Run, {'status': 'interrupted', 'completed_at': completed,
                'error_code': 'worker_interrupted', 'error_message': '执行进程中断，等待同一 Attempt 恢复',
                'heartbeat_at': completed}, Run.id == int(run['id']))
            orm.change(cur, Attempt, {'active_execution_id': None, 'updated_at': completed},
                       Attempt.id == int(run['attempt_id']))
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
        rows = recovery_orm.stale_runs(
            cur, seconds=int(max(30, stale_seconds)), completed_at=registration._now(),
        )
        try:
            items = [(int(row[0]), int(row[1])) for row in rows]
        except (KeyError, TypeError, IndexError):
            items = [(int(row["id"]), int(row["attempt_id"])) for row in rows]
        for _run_id, attempt_id in items:
            orm.change(cur, Attempt, {"active_execution_id": None, "updated_at": registration._now()}, Attempt.id == attempt_id)
    return len(items)



def close_stuck_running_jobs(*, stale_seconds: int = 900, limit: int = 50) -> int:
    """收口长时间没有任何进展的 running 任务（HTTP 卡死等）。

    阈值远高于正常等码窗口（300s），避免误杀；只是最后的安全网。
    """
    registration.init()
    from core.storage.registration import jobs_repository

    with registration._connect() as conn, conn.cursor() as cur:
        rows = recovery_orm.stuck_job_ids(cur, seconds=int(max(300, stale_seconds)), limit=max(1, int(limit)))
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
        rows = recovery_orm.interrupted_job_ids(cur, limit=max(1, int(limit)))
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
