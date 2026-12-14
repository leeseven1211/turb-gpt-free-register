"""清除注册任务及其日志和统一任务来源标记。"""

from __future__ import annotations

from core.storage.orm import closing_job_access as _mapped

import logging
from typing import Any

from core.operations import run_log as task_run_log
from core.storage import records as record_store

logger = logging.getLogger("core.storage.registration.jobs_repository")


def delete_job(job_id: int, *, delete_log: bool = True, allow_running: bool = False) -> bool:
    """
    删除一个注册任务记录；默认同时删除该任务日志文件。返回是否删除到记录。
    默认不删除 running 任务，避免后台线程仍在执行但前端记录消失。
    """
    deleted, _skipped = delete_jobs(
        [job_id], delete_log=delete_log, allow_running=allow_running
    )
    return bool(deleted)


def delete_jobs(job_ids: list[int], *, delete_log: bool = True, allow_running: bool = False) -> tuple[list[dict], list[dict]]:
    """一条 SQL 批量删除任务；状态判断与删除原子完成。"""
    ids = {int(value) for value in (job_ids or [])}
    if not ids:
        return [], []
    where = "id = ANY(%s)"
    params: list[Any] = [sorted(ids)]
    if not allow_running:
        where += " AND COALESCE(status, '') NOT IN ('running', 'stopping')"
    rows = record_store.delete_rows_where_returning(
        record_store.JOBS,
        where=where,
        params=params,
    )
    seen = {int(row["id"]) for row in rows}
    missing = ids - seen
    current = {
        int(row["id"]): row
        for row in record_store.list_rows(
            record_store.JOBS,
            where="id = ANY(%s)",
            params=(sorted(missing),),
            order_by="id",
        )
    } if missing else {}
    skipped = [
        {
            "id": job_id,
            "reason": "运行中，不能删除" if current.get(job_id, {}).get("status") in {"running", "stopping"} else "任务不存在",
        }
        for job_id in sorted(missing)
    ]
    if rows:
        try:
            from core import operation_task_store

            operation_task_store.mark_registration_jobs_deleted(int(row["id"]) for row in rows)
        except Exception:
            logger.exception("标记统一任务来源已删除失败：job_ids=%s", sorted(seen))
    if delete_log:
        for row in rows:
            log_file = row.get("log_file")
            if not log_file:
                continue
            try:
                task_run_log.resolve_path(str(log_file)).unlink(missing_ok=True)
            except Exception:
                pass
    return rows, skipped


def delete_registration_jobs_many(job_ids: list[int]) -> tuple[list[dict], list[dict]]:
    """删除本地 Job，保留已关联的 RegistrationRun 及其历史标识。"""
    ids = sorted(set(job_ids))
    if not ids:
        return [], []

    from core import db
    from core.storage import postgres, registration
    from core.storage.operations import projection
    from core.storage.operations.projection_registration_run import _project_cancelled_registration_jobs

    registration.init()
    jobs = postgres.qualified(record_store.JOBS.name)
    runs = postgres.qualified("registration_runs")
    with record_store.transaction() as conn, conn.cursor() as cur:
        _mapped_result = _mapped.registration(
            cur,
            _mapped.select(_mapped.Job.id, _mapped.Job.status)
            .where(_mapped.any_values(_mapped.Job.id, ids))
            .order_by(_mapped.Job.id)
            .with_for_update(),
        )
        selected = {row["id"]: row["status"] for row in _mapped_result.fetchall()}
        _mapped_result = _mapped.registration(
            cur,
            _mapped.select(_mapped.FactRun.job_id, _mapped.FactRun.status)
            .where(_mapped.any_values(_mapped.FactRun.job_id, ids))
            .order_by(_mapped.FactRun.job_id)
            .with_for_update(),
        )
        run_statuses = {row["job_id"]: row["status"] for row in _mapped_result.fetchall()}
        protected = {
            job_id for job_id, status in selected.items()
            if status in {"running", "stopping"} or run_statuses.get(job_id) == "running"
        }
        eligible = selected.keys() - protected
        pending = [job_id for job_id in eligible if selected[job_id] == "pending"]
        completed_at = db._registration_now()
        reason = "用户删除排队任务"
        db._cancel_queued_registration_runs(conn, pending, completed_at=completed_at, error_message=reason)
        if eligible:
            _mapped.registration(
                cur,
                _mapped.update(_mapped.FactRun)
                .values(
                    data=_mapped.FactRun.data.op("||")(
                        _mapped.func.jsonb_build_object(
                            _mapped.cast("deleted_job_id", _mapped.Text), _mapped.FactRun.job_id
                        )
                    ),
                    job_id=None,
                )
                .where(_mapped.any_values(_mapped.FactRun.job_id, sorted(eligible))),
            )
            deleted = record_store.delete_rows_where_returning(
                record_store.JOBS, where="id = ANY(%s)", params=(sorted(eligible),), conn=conn,
            )
        else:
            deleted = []

    if pending:
        _project_cancelled_registration_jobs(pending, completed_at=completed_at, error_message=reason)
    if deleted:
        try:
            projection.mark_registration_jobs_deleted(row["id"] for row in deleted)
        except Exception:
            projection.logger.exception("标记批量注册任务来源已删除失败")
    for row in deleted:
        if row.get("log_file"):
            try:
                task_run_log.resolve_path(str(row["log_file"])).unlink(missing_ok=True)
            except (OSError, ValueError):
                projection.logger.warning("删除注册任务 #%s 日志失败", row["id"])

    skipped = [
        {"id": job_id, "reason": "运行中，不能删除" if job_id in protected else "任务不存在"}
        for job_id in ids if job_id not in eligible
    ]
    return deleted, skipped
