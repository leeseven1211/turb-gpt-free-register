"""按任务身份、账号及重试链读取注册作业。"""
from __future__ import annotations

from core.storage.orm.array_predicates import array_member
from core.storage import postgres as postgres_store, records as record_store
from core.storage.task_query_context import readonly_task_query
from core.storage.orm.record_entities import MODELS
from core.storage.registration import orm_facts as orm


def list_jobs(limit: int = 100) -> list[dict]:
    return record_store.list_rows(record_store.JOBS, order_by="id DESC", limit=max(1, int(limit)))


def get_job(job_id: int) -> dict | None:
    return record_store.get_row(record_store.JOBS, int(job_id))


def get_latest_registration_job_for_account(account_id: int) -> dict | None:
    """Find the newest registration execution that can be resumed for an account."""
    rows = record_store.list_rows(
        record_store.JOBS,
        where='"account_id" = %s AND "job_type" IN (%s, %s)',
        params=(int(account_id), "registration", "registration_resume"),
        order_by='"id" DESC',
        limit=1,
    )
    return rows[0] if rows else None


def get_successful_retry_for_job(job_id: int) -> dict | None:
    """返回同一任务链中已成功的其他重试任务，用于保留原任务历史状态并阻止重复重试。

    条件下推到 SQL：get_retry_info 会对列表里每一条任务调用本函数，全表扫描
    在这里会退化成 N+1。root_job_id 上有索引。
    """
    source = record_store.get_row(record_store.JOBS, int(job_id))
    if source is None:
        return None
    root_id = int(source.get("root_job_id") or source.get("id") or 0)
    matches = record_store.list_rows(
        record_store.JOBS,
        where='"root_job_id" = %s AND "status" = %s AND id <> %s',
        params=(root_id, "success", int(job_id)),
        order_by="id DESC",
        limit=1,
    )
    return matches[0] if matches else None


def get_successful_retries_for_jobs(jobs: list[dict]) -> dict[int, dict]:
    """一次查询返回每条任务同链上的成功重试，供管理列表批量投影。"""
    rows = [row for row in (jobs or []) if row.get("id") is not None]
    if not rows:
        return {}
    if not readonly_task_query():
        record_store.init()
    from psycopg.rows import dict_row

    roots = sorted({int(row.get("root_job_id") or row.get("id") or 0) for row in rows})
    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        Job = MODELS['registration_jobs']
        successes = orm.rows(cur, Job, array_member(Job.root_job_id, roots), Job.status == 'success',
            fields=[Job.id, Job.root_job_id, Job.status, Job.account_id, Job.email, Job.batch_id], order=(Job.id.desc(),))
    by_root: dict[int, list[dict]] = {}
    for success in successes:
        root_id = int(success.get("root_job_id") or success.get("id") or 0)
        by_root.setdefault(root_id, []).append(success)
    out: dict[int, dict] = {}
    for row in rows:
        job_id = int(row["id"])
        root_id = int(row.get("root_job_id") or job_id)
        match = next((item for item in by_root.get(root_id, []) if int(item.get("id") or 0) != job_id), None)
        if match is not None:
            out[job_id] = match
    return out


def list_jobs_for_stop(batch_id: str) -> list[dict]:
    """停止整批前读取完整作业，保留默认 ID 顺序。"""
    return record_store.list_rows(record_store.JOBS, where="batch_id = %s", params=(batch_id,))
