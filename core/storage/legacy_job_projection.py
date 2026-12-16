"""旧注册任务的 Attempt、Run 和任务投影兼容桥。"""
from __future__ import annotations



def _ensure_compat_schema(name: str, initializer) -> None:
    """Initialize one compatibility schema once per process/schema, safely."""
    ready_key = f"{owner.postgres_store.database_url()}::{owner.postgres_store.schema_name()}"
    with owner._LOCK:
        if owner._COMPAT_SCHEMA_READY_KEYS.get(name) == ready_key:
            return
    # The local flag avoids taking a database lock on every projection write. The
    # transaction-level lock is only needed while each worker initializes its own
    # view of the shared, additive compatibility schema.
    with owner.record_store.transaction() as conn:
        owner.record_store.advisory_xact_lock(conn, owner._COMPAT_SCHEMA_LOCK_KEY)
        with owner._LOCK:
            if owner._COMPAT_SCHEMA_READY_KEYS.get(name) == ready_key:
                return
        initializer()
        with owner._LOCK:
            owner._COMPAT_SCHEMA_READY_KEYS[name] = ready_key


def _sync_operation_job(job_id: int) -> None:
    """迁移期兼容桥：旧注册执行写入后，立即刷新统一任务投影。

    旧表仍是回滚落点，因此投影异常不能反过来覆盖或删除旧数据；异常会完整记录，
    `migrate_unified_task_center.py --apply` 可随时幂等修复。
    """
    try:
        from core import operation_task_store

        owner._ensure_compat_schema("operation", operation_task_store.init)
        operation_task_store.sync_registration_job(int(job_id))
    except Exception:
        owner.logger.exception("同步统一任务中心失败：registration_job_id=%s", job_id)


def _ensure_registration_attempt_job(row: dict, *, conn=None) -> None:
    """Create/link the durable Attempt before the compatibility projection.

    ``registration_jobs`` remains the legacy execution row, but every new job and
    retry must carry an explicit Attempt link.  Failures here are surfaced to the
    caller: silently creating an unlinked execution would make recovery unsafe.
    """
    from core.storage import registration

    from core.storage.registration.run_repository import _start_run

    if conn is None:
        registration.init()
        with owner.record_store.transaction() as active:
            _ensure_registration_attempt_job(row, conn=active)
        return
    job_data = row.get("data") if isinstance(row.get("data"), dict) else {}
    attempt_data = job_data
    snapshot = job_data.get("config_snapshot")
    if (row.get("parent_job_id") and isinstance(snapshot, dict)
            and snapshot.get("registration_driver") == "roxy"
            and "retry_proxy_country_override" in snapshot):
        # 显式换国家只属于这次子任务；其 Run 保留完整快照，原 Attempt
        # 仍保存最初的注册配置，其他元数据继续按既有规则合并。
        attempt_data = {key: value for key, value in job_data.items() if key != "config_snapshot"}
    attempt = registration.ensure_attempt_for_job(int(row["id"]), conn=conn, data=attempt_data)
    attempt_id = int(attempt["id"])
    row["attempt_id"] = attempt_id
    # A legacy job is still one concrete execution.  Persist its Run #1 at the
    # same compatibility boundary; retries receive another Run under this Attempt.
    _start_run(
        attempt_id, conn=conn,
        job_id=int(row["id"]),
        action_type=str(row.get("job_type") or "registration"),
        execution_id=row.get("execution_id"),
        worker_pid=row.get("worker_pid"),
        data=job_data,
    )


# 定义先完成，再绑定唯一门面，支持辅助模块首次导入。
import core.storage.db_legacy as owner
