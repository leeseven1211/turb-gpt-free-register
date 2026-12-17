"""注册任务的状态流转、执行领取及排队取消。"""
from __future__ import annotations

import logging
from typing import Any, Iterable

from core.storage.orm.array_predicates import array_member
from core.storage import registration
from core.storage import records as record_store
from core.storage.orm.registration_entities import RegistrationRun as Run
from core.storage.registration import orm_facts as orm
from core.storage.registration.job_source_writes import queue_job, queue_jobs
from core.storage.registration.job_legacy_callbacks import _patch_job, _registration_now, _sync_operation_job

logger = logging.getLogger(__name__)


def update_job(
    job_id: int,
    *,
    status: str | None = None,
    email: str | None = None,
    error: str | None = None,
    started_at: str | None = None,
    completed_at: str | None = None,
    account_id: int | None = None,
    proxy_provider: str | None = None,
    proxy_status: str | None = None,
    proxy_endpoint: str | None = None,
    proxy_exit_ip: str | None = None,
    proxy_region: str | None = None,
    proxy_acquired_at: str | None = None,
    proxy_expires_at: str | None = None,
) -> None:
    changes = {
        key: value
        for key, value in {
            "status": status,
            "email": email,
            "error_message": error,
            "started_at": started_at,
            "completed_at": completed_at,
            "account_id": account_id,
            "proxy_provider": proxy_provider,
            "proxy_status": proxy_status,
            "proxy_endpoint": proxy_endpoint,
            "proxy_exit_ip": proxy_exit_ip,
            "proxy_region": proxy_region,
            "proxy_acquired_at": proxy_acquired_at,
            "proxy_expires_at": proxy_expires_at,
        }.items()
        if value is not None
    }
    if changes:
        # 任务状态和进度由多个线程同时更新，不能再用全量快照写回；否则停止请求
        # 可能刚写入 stopping，就被另一个线程的旧快照覆盖回 running。
        _patch_job(job_id, changes)


def _cancel_queued_registration_runs(conn, job_ids: Iterable[int], *, completed_at: str, error_message: str) -> None:
    """在取消 Job 的事务内收口尚未开始的 RegistrationRun。"""
    ids = [int(job_id) for job_id in job_ids]
    if not ids:
        return
    with conn.cursor() as cur:
        orm.change(cur, Run, {'status': 'cancelled', 'completed_at': completed_at,
                             'heartbeat_at': completed_at, 'error_message': error_message},
                   array_member(Run.job_id, ids), Run.status == 'queued')


def transition_job_status(
    job_id: int,
    from_statuses: tuple[str, ...] | list[str] | set[str],
    to_status: str,
    **changes,
) -> bool:
    """只在当前状态仍属于 from_statuses 时完成一次状态转换。"""
    allowed = tuple(str(item) for item in from_statuses if str(item))
    if not allowed:
        return False
    placeholders = ", ".join("%s" for _ in allowed)
    changes = dict(changes)
    changes["status"] = str(to_status)
    pending_cancel = to_status == "cancelled" and set(allowed) == {"pending"}
    if pending_cancel:
        completed_at = changes.get("completed_at") or _registration_now()
        changes["completed_at"] = completed_at
    registration.init()
    with record_store.transaction() as conn:
        changed = record_store.claim_row(
            record_store.JOBS,
            int(job_id),
            changes=changes,
            guard=f'"status" IN ({placeholders})',
            guard_params=allowed,
            conn=conn,
        )
        if changed:
            if pending_cancel:
                _cancel_queued_registration_runs(
                    conn, (job_id,), completed_at=completed_at,
                    error_message=str(changes.get("error_message") or "用户手动取消"),
                )
            queue_job(conn, job_id)
    if changed:
        _sync_operation_job(job_id)
    return changed


def claim_job_for_execution(
    job_id: int, *, started_at: str | None = None,
    execution_id: str | None = None, conn=None, admitted_row: bool = False,
) -> bool | dict | None:
    """旧入口返回布尔值。准入事务一次领取、清除等待原因并返回实际命中的业务行。"""
    if conn is not None:
        changes = {"status": "running", "started_at": started_at or _registration_now()}
        if execution_id is not None:
            changes["execution_id"] = str(execution_id)
        if admitted_row:
            changes["concurrency_blocked_by"] = []
        # 准入锁内不另开连接，返回的行与待办在同一个保存点内接受账号复核。
        rows = record_store.patch_rows_where_returning(
            record_store.JOBS, changes=changes,
            where=lambda job: (job.id == int(job_id)) & (job.status == "pending"),
            id_only=not admitted_row, conn=conn,
        )
        if rows:
            queue_job(conn, job_id)
        if admitted_row:
            return rows[0] if rows else None
        return bool(rows)
    if admitted_row:
        raise ValueError("返回领取记录需要已有准入事务")
    return transition_job_status(
        job_id,
        ("pending",),
        "running",
        started_at=started_at or _registration_now(),
        **({"execution_id": str(execution_id)} if execution_id is not None else {}),
    )


def cancel_pending_jobs(*, batch_id: str | None = None) -> int:
    """一次性取消排队任务；可限定到某个批次。"""
    where = '"status" = %s'
    params: list[Any] = ["pending"]
    if batch_id:
        where += ' AND "batch_id" = %s'
        params.append(str(batch_id))
    completed_at = _registration_now()
    error_message = "用户手动取消"
    registration.init()
    with record_store.transaction() as conn:
        cancelled_rows = record_store.patch_rows_where_returning(
            record_store.JOBS,
            changes={
                "status": "cancelled",
                "completed_at": completed_at,
                "error_message": error_message,
            },
            where=where,
            params=params,
            conn=conn,
        )
        _cancel_queued_registration_runs(
            conn, (row["id"] for row in cancelled_rows),
            completed_at=completed_at, error_message=error_message,
        )
        queue_jobs(conn, (row["id"] for row in cancelled_rows))
    for row in cancelled_rows:
        _sync_operation_job(int(row["id"]))
    return len(cancelled_rows)


def cancel_pending_jobs_many(
    job_ids: Iterable[int] | None = None,
    *,
    batch_id: str | None = None,
) -> int:
    """收口仍待执行的注册 Job 和 RegistrationRun，保留业务 Attempt。"""
    from core import db
    from core.storage.operations.projection_registration_run import _project_cancelled_registration_jobs

    where = '"status" = %s'
    params: list[Any] = ["pending"]
    if job_ids is not None:
        ids = list(dict.fromkeys(int(job_id) for job_id in job_ids))
        if not ids:
            return 0
        where += " AND id = ANY(%s)"
        params.append(ids)
    if batch_id is not None:
        where += ' AND "batch_id" = %s'
        params.append(batch_id)

    completed_at = db._registration_now()
    error_message = "用户手动取消"
    registration.init()
    with record_store.transaction() as conn:
        cancelled = record_store.patch_rows_where_returning(
            record_store.JOBS,
            changes={"status": "cancelled", "completed_at": completed_at, "error_message": error_message},
            where=where,
            params=params,
            conn=conn,
            id_only=True,
        )
        ids = [row["id"] for row in cancelled]
        db._cancel_queued_registration_runs(conn, ids, completed_at=completed_at, error_message=error_message)
        pending_ids = queue_jobs(conn, ids)
    if ids and _project_cancelled_registration_jobs(ids, completed_at=completed_at, error_message=error_message):
        from core.storage.registration import projection_pending

        try:
            with record_store.transaction() as conn:
                projection_pending.ack(conn, pending_ids)
        except Exception:
            # 取消与投影都已提交；未确认的待办由投影 Worker 幂等补偿。
            logger.exception("批量取消后确认投影待办失败，保留 %s 条供重试", len(pending_ids))
    return len(ids)
