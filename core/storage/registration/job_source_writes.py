"""同一 Job 的 JSON 增量与投影待办一起提交，释放源端锁后才同步。"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field

from core.storage import records, registration
from core.storage._common import job_lock
from core.storage.registration.job_legacy_callbacks import _sync_operation_job


def transition_payload(stage: str, item: dict) -> dict:
    """原始转换只在同一事务内传递，由待办仓储统一白名单过滤和脱敏。"""
    return {"stage": stage, "transition": item}


def queue_job(conn, job_id: int, payload: dict | None = None, *, available_now: bool = False) -> int:
    from core.storage.registration import projection_pending

    return projection_pending.enqueue(conn, "job", int(job_id), payload or {}, available_now=available_now)


def queue_jobs(conn, job_ids) -> list[int]:
    from core.storage.registration import projection_pending

    ids = [int(job_id) for job_id in job_ids]
    return projection_pending.enqueue_many(conn, "job", ids) if ids else []


def patch_job(job_id: int, changes: dict) -> bool:
    """普通列更新沿用单条原子写。邮箱是否已首绑由投影侧核对。"""
    registration.init()
    metadata = all(key == "email" or key.startswith("proxy_") for key in changes)
    with records.transaction() as conn:
        changed = records.patch_row(records.JOBS, int(job_id), changes, conn=conn)
        if changed:
            queue_job(conn, job_id, {"metadata": True} if metadata else {})
    if changed:
        _sync_operation_job(job_id)
    return changed


@dataclass
class _Mutation:
    row: dict | None
    changes: dict = field(default_factory=dict)
    payload: dict = field(default_factory=dict)


@contextmanager
def mutate_job(job_id: int, *, sync_projection: bool = True):
    """先在行锁内读到最新快照，再合并当前转换，避免另一进程覆盖步骤。"""
    registration.init()
    with job_lock(int(job_id)), records.transaction() as conn:
        mutation = _Mutation(records.get_row(records.JOBS, int(job_id), conn=conn, for_update=True))
        yield mutation
        if not mutation.changes:
            return
        if not records.patch_row(records.JOBS, int(job_id), mutation.changes, conn=conn):
            raise LookupError("任务不存在")
        queue_job(conn, job_id, mutation.payload, available_now=not sync_projection)
    if sync_projection:
        _sync_operation_job(job_id)
