"""创建注册任务及任务链里的重试记录。"""
from __future__ import annotations

import uuid

from core.operations import run_log as task_run_log
from core.storage import records as record_store
from core.storage._common import _now_utc
from core.storage.registration.job_source_writes import queue_job
from core.storage.registration.job_legacy_callbacks import _ensure_registration_attempt_job, _sync_operation_job


def _new_job_row(
    *,
    email_source: str,
    job_type: str = "registration",
    parent_job_id: int | None = None,
    root_job_id: int | None = None,
    retry_attempt: int = 0,
    retry_action: str | None = None,
    email: str | None = None,
    account_id: int | None = None,
    batch_id: str | None = None,
    batch_index: int | None = None,
    batch_size: int | None = None,
    batch_workers: int | None = None,
    data: dict | None = None,
) -> dict:
    job_uuid = str(uuid.uuid4())
    log_file = task_run_log.build_path(
        task_uuid=job_uuid,
        run_no=max(1, int(retry_attempt or 0) + 1),
        run_uuid=job_uuid,
    )
    task_run_log.resolve_path(log_file, for_write=True).parent.mkdir(parents=True, exist_ok=True)
    return {
        "job_uuid": job_uuid,
        "job_type": job_type,
        "parent_job_id": parent_job_id,
        "root_job_id": root_job_id,
        "retry_attempt": int(retry_attempt or 0),
        "retry_action": retry_action,
        "email_source": email_source,
        "batch_id": str(batch_id or job_uuid),
        "batch_index": int(batch_index or 1),
        "batch_size": int(batch_size or 1),
        "batch_workers": int(batch_workers or 1),
        "email": email,
        "status": "pending",
        "error_message": None,
        "log_file": log_file,
        "started_at": None,
        "completed_at": None,
        "account_id": account_id,
        "progress_stage": None,
        "progress_updated_at": None,
        "progress_steps": {},
        "data": dict(data or {}),
        "proxy_provider": None,
        "proxy_status": None,
        "proxy_endpoint": None,
        "proxy_exit_ip": None,
        "proxy_region": None,
        "proxy_acquired_at": None,
        "proxy_expires_at": None,
        "created_at": _now_utc(),
    }


def create_job(
    email_source: str,
    *,
    batch_id: str | None = None,
    batch_index: int | None = None,
    batch_size: int | None = None,
    batch_workers: int | None = None,
    data: dict | None = None,
) -> dict:
    """创建一个首次执行的 pending 注册任务。"""
    from core.storage import registration

    registration.init()
    row = _new_job_row(
        email_source=email_source,
        batch_id=batch_id,
        batch_index=batch_index,
        batch_size=batch_size,
        batch_workers=batch_workers,
        data=data,
    )
    with record_store.transaction() as conn:
        row["id"] = record_store.insert_row(record_store.JOBS, row, conn=conn)
        _ensure_registration_attempt_job(row, conn=conn)
        queue_job(conn, row["id"])
    _sync_operation_job(int(row["id"]))
    return dict(row)


def create_retry_job(
    source_job_id: int,
    *,
    job_type: str,
    email_source: str,
    email: str | None = None,
    account_id: int | None = None,
    batch_id: str | None = None,
    batch_index: int | None = None,
    batch_size: int | None = None,
    batch_workers: int | None = None,
    data: dict | None = None,
) -> tuple[dict, bool]:
    """原子创建重试子任务；同一任务链已有活跃任务时直接复用。"""
    from core.storage import registration

    registration.init()
    source_id = int(source_job_id)
    row: dict | None = None
    with record_store.transaction() as conn:
        source = record_store.get_row(record_store.JOBS, source_id, conn=conn)
        if source is None:
            raise LookupError("任务不存在")
        root_id = int(source.get("root_job_id") or source_id)

        # 只有 retry 创建者需要串行化；事务级 advisory lock 跨进程有效，且不会
        # 把所有任务写入都退化为一个全局锁。拿锁后必须重新读取 source/active，
        # 因为等待期间另一个进程可能已经创建了子任务。
        record_store.advisory_xact_lock(conn, f"registration-retry:{root_id}")
        source = record_store.get_row(record_store.JOBS, source_id, conn=conn)
        if source is None:
            raise LookupError("任务不存在")
        if source.get("status") not in (
            "success", "failed", "partial_success", "stopped", "cancelled", "interrupted",
            "request_unknown", "manual_reconcile",
        ):
            raise ValueError(f"当前状态不支持重试：{source.get('status')}")

        active_states = ("pending", "running", "stopping")
        placeholders = ", ".join("%s" for _ in active_states)
        active_rows = record_store.list_rows(
            record_store.JOBS,
            where=f'id <> %s AND "root_job_id" = %s AND "status" IN ({placeholders})',
            params=(source_id, root_id, *active_states),
            order_by="id",
            limit=1,
            conn=conn,
        )
        active = active_rows[0] if active_rows else None
        if active is not None:
            if active.get("job_type", "registration") != job_type:
                raise ValueError(f"已有其他类型重试任务 #{active.get('id')} 在排队或运行中")
            return dict(active), False

        history_rows = record_store.list_rows(
            record_store.JOBS,
            where='id = %s OR "root_job_id" = %s',
            params=(root_id, root_id),
            order_by="id",
            conn=conn,
        )
        attempts = []
        for item in history_rows:
            try:
                attempts.append(int(item.get("retry_attempt") or 0))
            except (TypeError, ValueError):
                continue
        row = _new_job_row(
            email_source=email_source,
            job_type=job_type,
            parent_job_id=source_id,
            root_job_id=root_id,
            retry_attempt=(max(attempts) if attempts else 0) + 1,
            retry_action={
                "codex_retry": "codex",
                "twofa_retry": "twofa",
                "registration_resume": "registration_resume",
            }.get(job_type, "registration"),
            email=email,
            account_id=account_id,
            batch_id=batch_id,
            batch_index=batch_index,
            batch_size=batch_size,
            batch_workers=batch_workers,
            data=data,
        )
        row["id"] = record_store.insert_row(record_store.JOBS, row, conn=conn)
        _ensure_registration_attempt_job(row, conn=conn)
        queue_job(conn, row["id"])

    _sync_operation_job(int(row["id"]))
    return dict(row), True
