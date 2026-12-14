"""统一任务投影的兼容入口、事务编排与 worker。"""

from __future__ import annotations

from core.storage.orm import closing_job_access as _mapped

import logging
import os
import threading
import time
from typing import Iterable

from core.runtime.periodic import StopBudget, join_stopped
from core.storage import records as record_store
from core.storage.operations import common as _common
from core.storage.operations import projection_orm as orm
from core.storage.orm.operation_entities import OperationBatch as Batch, OperationTask as Task
from core.storage.operations import projection_audit
from core.storage.operations import schema as _schema
from core.storage.operations.projection_account import _upsert_account_batch, _upsert_account_task, sync_account_task
from core.storage.operations.projection_audit import reconcile_all, verify
from core.storage.operations.projection_batches import (
    _effective_batch_status_counts,
    _lock_projection_batch,
    _refresh_batch,
    _refresh_batches,
    _upsert_batch,
)
from core.storage.operations.projection_events import (
    _compat_registration_event_detail,
    _project_registration_fact_events,
    _upsert_account_event,
)
from core.storage.operations.projection_queue import (
    _claim_projection_cur,
    _complete_projection,
    _enqueue_batch_projection_cur,
    _fail_projection,
    _lock_existing_projection_queue,
    _projection_backoff,
    claim_projection,
    enqueue_batch_projection,
)
from core.storage.operations.projection_registration_attempt import (
    _lookup_task,
    _next_registration_actions,
    _registration_run_cause_summary,
    _registration_task_type,
    _upsert_attempt,
)
from core.storage.operations.projection_registration_diagnostics import (
    _correct_registration_failure_projection,
    refresh_registration_diagnostic,
)
from core.storage.operations.projection_registration_job import _upsert_registration_job
from core.storage.operations.projection_terminal import _repair_terminal_run_projection, _repair_terminal_task_projection

logger = logging.getLogger('core.storage.operation')

_PROJECTION_WORKER_LOCK = threading.Lock()
_PROJECTION_STOP = threading.Event()
_PROJECTION_WAKE = threading.Event()
_PROJECTION_WORKER: threading.Thread | None = None
_PROJECTION_WRITE_RETRY_LIMIT = 3
_PROJECTION_WRITE_RETRY_DELAY_SECONDS = 0.05


def _run_projection_write_with_retry(write, *, operation_name: str = "projection"):
    """Retry only PostgreSQL deadlocks around one idempotent projection write."""
    from psycopg.errors import DeadlockDetected

    for attempt in range(_PROJECTION_WRITE_RETRY_LIMIT):
        try:
            return write()
        except DeadlockDetected:
            if attempt + 1 >= _PROJECTION_WRITE_RETRY_LIMIT:
                raise
            delay = _PROJECTION_WRITE_RETRY_DELAY_SECONDS * (attempt + 1)
            logger.warning(
                "统一任务投影遇到 deadlock，准备重试 (%s/%s): operation=%s",
                attempt + 1,
                _PROJECTION_WRITE_RETRY_LIMIT - 1,
                operation_name,
            )
            time.sleep(delay)
    raise RuntimeError("统一任务投影重试流程异常结束")


def _project_claimed_batch(claimed: dict) -> None:
    batch_id = int(claimed["batch_id"])
    if str(claimed.get("batch_source_system") or "") == "registration_batches":
        try:
            from core.storage import registration

            registration.init()
        except Exception:
            # A deployment may still be on the legacy schema; refresh counts
            # anyway and let the queue retry when the additive tables appear.
            logger.debug("注册事实表尚未就绪，跳过事实事件投影", exc_info=True)
    # 每段释放自己的写锁后才进入下一段，避免与同步的 Batch→Task→Run
    # 以及运行时的 Run→Task→Batch 锁顺序形成循环。各段均可幂等重放；
    # 只有全部完成后才确认队列，失败及段间新事件仍由持久队列恢复。
    for project in (
        _repair_terminal_run_projection,
        _repair_terminal_task_projection,
        _project_registration_fact_events,
    ):
        with _common._connect() as conn, conn.cursor() as cur:
            project(cur, batch_id)
    with _common._connect() as conn, conn.cursor() as cur:
        _refresh_batches(cur, [batch_id])


def run_projection_once(*, worker_id: str | None = None) -> dict | None:
    """Claim, project and settle one batch; projection errors are durable."""
    from core.runtime.execution_access import execution_owner_valid
    if not execution_owner_valid():
        return None
    claimed = claim_projection(worker_id=worker_id)
    if not claimed:
        return None
    batch_id = int(claimed["batch_id"])
    queue_id = int(claimed["id"])
    try:
        _project_claimed_batch(claimed)
    except Exception as exc:
        logger.exception("统一任务中心批次投影失败：batch_id=%s", batch_id)
        return _fail_projection(batch_id, queue_id, exc)
    return _complete_projection(batch_id, queue_id)


def drain_projection_queue(*, limit: int = 100, worker_id: str | None = None) -> list[dict]:
    results: list[dict] = []
    for _ in range(max(0, min(5000, int(limit or 100)))):
        result = run_projection_once(worker_id=worker_id)
        if result is None:
            break
        results.append(result)
    return results


def _projection_worker_loop(interval_seconds: float) -> None:
    identifier = f"projection-{os.getpid()}-{threading.get_ident()}"
    while not _PROJECTION_STOP.is_set():
        try:
            if run_projection_once(worker_id=identifier) is None:
                _PROJECTION_WAKE.wait(max(0.05, float(interval_seconds)))
                _PROJECTION_WAKE.clear()
        except Exception:
            logger.exception("统一任务中心投影 worker 轮询失败")
            _PROJECTION_STOP.wait(max(0.1, float(interval_seconds)))


def start_projection_worker(*, interval_seconds: float = 1.0) -> bool:
    global _PROJECTION_WORKER
    from core.runtime.execution_access import component_start_allowed
    if not component_start_allowed():
        return False
    with _PROJECTION_WORKER_LOCK:
        if _PROJECTION_WORKER is not None and _PROJECTION_WORKER.is_alive():
            return False
        _PROJECTION_STOP.clear()
        _PROJECTION_WAKE.clear()
        _PROJECTION_WORKER = threading.Thread(
            target=_projection_worker_loop,
            args=(max(0.05, float(interval_seconds)),),
            name="operation-projection",
            daemon=True,
        )
        _PROJECTION_WORKER.start()
        return True


def stop_projection_worker(*, timeout: float = 2.0) -> bool:
    global _PROJECTION_WORKER
    budget = StopBudget(timeout)
    if not _PROJECTION_WORKER_LOCK.acquire(timeout=budget.remaining()):
        return False
    try:
        worker = _PROJECTION_WORKER
        _PROJECTION_STOP.set()
        _PROJECTION_WAKE.set()
    finally:
        _PROJECTION_WORKER_LOCK.release()
    if not join_stopped(worker, budget):
        return False
    if not _PROJECTION_WORKER_LOCK.acquire(timeout=budget.remaining()):
        return False
    try:
        if _PROJECTION_WORKER is worker:
            _PROJECTION_WORKER = None
        return not bool(_PROJECTION_WORKER and _PROJECTION_WORKER.is_alive())
    finally:
        _PROJECTION_WORKER_LOCK.release()


def projection_worker_status() -> dict[str, object]:
    """Return process-local projection worker state for readiness checks.

    This deliberately does not query PostgreSQL or expose queue payloads.  A
    health endpoint can combine this liveness signal with its own database
    check without making the status function mutate storage.
    """
    with _PROJECTION_WORKER_LOCK:
        worker = _PROJECTION_WORKER
        return {
            "started": worker is not None,
            "alive": bool(worker and worker.is_alive()),
            "stopping": bool(worker and worker.is_alive() and _PROJECTION_STOP.is_set()),
            "name": worker.name if worker is not None else None,
        }


def repair_stale_compatibility_projections(*, limit: int = 500) -> int:
    return projection_audit.repair_stale_compatibility_projections(
        limit=limit, sync_registration_job=sync_registration_job, sync_account_task=sync_account_task,
        logger=logger,
    )


def sync_registration_job(job_id: int) -> None:
    """同步一条注册执行。调用方可在每次旧表更新后调用，失败应显式暴露。"""
    _schema.init_operation_schema()
    record_store.init()
    job = record_store.get_row(record_store.JOBS, int(job_id))
    if not job:
        mark_registration_jobs_deleted([int(job_id)])
        return
    account = None
    if job.get("account_id") is not None:
        account = record_store.get_row(record_store.ACCOUNTS, int(job["account_id"]))
    if account is None and job.get("email"):
        rows = record_store.list_rows(
            record_store.ACCOUNTS,
            where="lower(email)=lower(%s)", params=(str(job["email"]),), order_by="id DESC", limit=1,
        )
        account = rows[0] if rows else None
    accounts_by_id = {int(account["id"]): account} if account and account.get("id") is not None else {}
    accounts_by_email = {
        str(account.get("email") or "").strip().lower(): account
    } if account else {}

    def _write_once():
        with _common._connect() as conn, conn.cursor() as cur:
            legacy_batch_id = str(job.get("batch_id") or "").strip()
            if legacy_batch_id:
                existing_batch = orm.first(cur, Batch, Batch.source_system == 'registration_batches',
                                           Batch.source_id == legacy_batch_id, fields=[Batch.id])
                if existing_batch:
                    _lock_existing_projection_queue(cur, int(existing_batch["id"]))
            operation_task_id = _upsert_registration_job(cur, job, accounts_by_id, accounts_by_email)
            projected = orm.first(cur, Task, Task.id == int(operation_task_id), fields=[Task.batch_id])
            if projected and projected.get("batch_id"):
                _enqueue_batch_projection_cur(
                    cur,
                    int(projected["batch_id"]),
                    reason="registration_job_updated",
                    source_system="registration_jobs",
                    source_id=str(job_id),
                )

    _run_projection_write_with_retry(_write_once, operation_name=f"registration_job:{job_id}")


def mark_registration_jobs_deleted(job_ids: Iterable[int]) -> None:
    ids = [str(int(value)) for value in job_ids]
    if not ids:
        return
    _schema.init_operation_schema()
    with _common._connect() as conn, conn.cursor() as cur:
        _mapped.operation(
            cur,
            _mapped.update(_mapped.Run)
            .values(data=_mapped.Run.data.op("||")(_mapped.cast({"source_deleted": True}, _mapped.JSONB)))
            .where(
                _mapped.Run.source_system == "registration_jobs",
                _mapped.any_values(_mapped.Run.source_id, ids),
            ),
        )


__all__ = ['enqueue_batch_projection', 'claim_projection', 'run_projection_once', 'drain_projection_queue', 'start_projection_worker', 'stop_projection_worker', 'projection_worker_status', 'reconcile_all', 'repair_stale_compatibility_projections', 'sync_registration_job', 'sync_account_task', 'mark_registration_jobs_deleted', 'verify']
