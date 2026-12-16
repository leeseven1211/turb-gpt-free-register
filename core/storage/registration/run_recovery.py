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



def _close_recovery_jobs(*, seconds: int | None, limit: int, error: str) -> int:
    from core.storage.operations import permits
    from core.storage.registration.job_legacy_callbacks import _sync_operation_job
    from core.storage.registration.job_source_writes import queue_jobs

    registration.init()
    permits.ensure_tables()
    with registration._connect() as conn, conn.cursor() as cur:
        candidates = recovery_orm.recovery_candidates(cur, seconds=seconds, limit=max(1, int(limit)))
        if not candidates:
            return 0
        completed_at = registration._now().isoformat(timespec="seconds")
        # 扫描阶段不占用准入锁，最终复查与写入期间阻止新执行取得许可。
        permits.admission_lock(conn)
        closed = recovery_orm.fail_recovery_candidates(
            cur, candidates, seconds=seconds, error=error, completed_at=completed_at,
        )
        queue_jobs(conn, closed)
    for job_id in closed:
        _sync_operation_job(job_id)
    return len(closed)


def close_stuck_running_jobs(*, stale_seconds: int = 900, limit: int = 50) -> int:
    """收口长期无进度、无有效许可且无近期 Run 心跳的 running 任务。"""
    return _close_recovery_jobs(
        seconds=int(max(300, stale_seconds)), limit=limit,
        error="worker_stuck: 执行超过 15 分钟无进展，已终止",
    )


def close_jobs_for_interrupted_runs(*, limit: int = 200) -> int:
    """把仍有 interrupted Run 但旧任务行仍 queued 或 running 的记录收口为失败。"""
    return _close_recovery_jobs(
        seconds=None, limit=limit, error="worker_interrupted: 执行进程中断，未写入终态",
    )
