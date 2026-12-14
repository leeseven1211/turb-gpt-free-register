"""持久补传 Codex 凭证；只请求 Sub2API，不执行 OpenAI 登录或刷新。"""

from __future__ import annotations

import logging
import threading

from core.integrations.sub2api import client
from core.operations import task_gateway
from core.operations.diagnostics.adapters import codex as diagnostics
from core.operations.runtime import OperationCancelled
from core.runtime import scheduler_state
from core.runtime.periodic import PeriodicThread
from core.storage import codex, sub2api as store
from core.storage import sub2api_work
from core.storage.sub2api_repair_ownership import credential_scope as binding_scope, job_binding_matches

logger = logging.getLogger(__name__)
TASK_TYPE = "sub2api_sync"
RESOURCE_FAMILY = "openai_interactive"
credential_generation = store.credential_generation
_START_LOCK = threading.Lock()
_SCHEDULER = PeriodicThread("sub2api-sync-producer")


class _Superseded(RuntimeError):
    """凭证已更新，旧执行只退出，由新代际继续补传。"""


class _Blocked(client.Sub2ApiSyncError):
    def __init__(self, status, code, message):
        super().__init__("read_credential", code, message)
        self.blocked_status = status


def _submit(row, conn):
    try:
        credential = _checked_reference(row, conn=conn)
    except _Blocked as exc:
        return {"accepted": False, "blocked_status": exc.blocked_status, "error_code": exc.code, "error": str(exc)}
    row["previous_generation"] = row["generation"]
    row.update(
        filename=credential["filename"],
        credential_id=int(credential["id"]),
        generation=credential_generation(credential["content"]),
    )
    key = f"sub2api:{row['id']}:{row['generation']}:{row['dispatch_no'] + 1}"
    return conn.submit_sync(row, key)


def _retry(task: dict) -> dict:
    """显式重跑绑定原补传目标，避免新 Run 与旧账本引用脱节。"""
    if task_gateway.operation_is_deactivated(task):
        return {"accepted": False, "deactivated": True, "error": "账号已废号，不能重跑"}
    if task.get("status") in store.ACTIVE:
        return {"accepted": False, "busy": True, "error": "任务仍在执行"}
    data = task.get("data") or {}
    job_id = data.get("sync_job_id")
    row = next((item for item in store.list_jobs() if item["id"] == job_id), None)
    if row is None:
        return {"accepted": False, "error": "原补传记录已不存在，无法确定重跑目标"}
    remote_id = row.get("remote_account_id") or row.get("target_key")
    return queue_sync(
        row["filename"],
        remote_account_ids=[int(remote_id)] if remote_id else None,
        trigger="manual", expected_backend=row["backend"],
        preferred_job_id=row["id"],
    )


def register_actions() -> None:
    task_gateway.register_operation_actions(
        TASK_TYPE,
        retry_handler=_retry,
        cancel_handler=task_gateway.default_operation_cancel,
        terminate_handler=task_gateway.default_operation_terminate,
    )


def register_handler() -> None:
    task_gateway.register_operation_handler(TASK_TYPE, _handle, config_allowlist=())
    register_actions()


def enqueue_due():
    """只投递已存在的补传记录，绝不产生 OAuth 或 Token 刷新任务。"""
    register_handler()
    backend = client.configured_backend_identity()
    result = store.enqueue_due(backend, _submit, include_retries=_enabled())
    # 已存在的 queued Run 也要唤醒；重启后由共享 dispatcher 收口失去 worker 的 Run。
    task_gateway.notify_dispatch()
    return result


def _enabled():
    from config import sub2api as cfg

    return bool(getattr(cfg, "SUB2API_SYNC_RETRY_ENABLED", False) or getattr(cfg, "SUB2API_MONITOR_ENABLED", False))


def _scheduler_loop():
    scheduler_state.run_periodic(
        task="sub2api_sync_retry",
        label="Sub2API 持久补传",
        work=enqueue_due,
        enabled=_scheduler_ready,
        interval_seconds=lambda: 15,
        initial_delay_seconds=0,
        stop=_SCHEDULER.stop_event,
        lifecycle=_SCHEDULER,
    )


def _scheduler_ready():
    if _enabled():
        return True
    try:
        backend = client.configured_backend_identity()
    except client.Sub2ApiSyncError:
        return False
    return store.has_dispatch_requests(backend)


def _register_scheduler_handler() -> None:
    register_handler()


def start_periodic_sync() -> bool:
    """Start one observable producer; work remains behind runtime admission."""
    try:
        started = _SCHEDULER.start(_scheduler_loop, before_start=_register_scheduler_handler)
    except Exception:
        logger.exception("Periodic scheduler start failed; it may be retried")
        return False

    # Managed loop starts at delay=0 and obeys admission. Preserve the old
    # synchronous best-effort request only for an unmanaged standalone caller.
    from core.runtime.process import get_runtime_context
    if started and get_runtime_context() is None and _enabled():
        try:
            enqueue_due()
        except client.Sub2ApiSyncError as exc:
            logger.warning("Sub2API startup enqueue deferred: stage=%s code=%s", exc.stage, exc.code)
        except Exception as exc:
            logger.warning("Sub2API startup enqueue deferred: %s", type(exc).__name__)

    return started


def stop_periodic_sync(timeout: float = 2.0) -> bool:
    return _SCHEDULER.stop(timeout)


def scheduler_status() -> dict:
    return _SCHEDULER.status(enabled=_enabled())


def status():
    counts = store.job_counts()
    return {**scheduler_status(), "counts": counts, "total": sum(counts.values())}

from .job_requests import (
    _credential_reference as _credential_reference,
    _checked_reference as _checked_reference,
    _read as _read,
    _ids as _ids,
    _response as _response,
    _queue as _queue,
    queue_sync as queue_sync,
    record_sync_failure as record_sync_failure,
    sync_credential_id as sync_credential_id,
    record_sync_success as record_sync_success,
)

from .job_execution import (
    _handle as _handle,
    _blocked_result as _blocked_result,
)
