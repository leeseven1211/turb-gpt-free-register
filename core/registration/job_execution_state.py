"""注册线程状态、运行实例登记和停止检查。"""

import logging
import threading

from core import db
from core.operations import run_log as task_run_log
from core.registration.admission import mark_execution_state

logger = logging.getLogger("core.registration_service")


def _activate_job(job_id: int) -> None:
    from core.registration import service

    service._THREAD_CTX.job_id = int(job_id)
    service._THREAD_CTX.debug_token = None
    # A worker thread can be reused by the executor.  Never leak a previous
    # registration's Attempt/Run identifiers into the next task.
    service._THREAD_CTX.attempt_id = None
    service._THREAD_CTX.run_id = None
    service._THREAD_CTX.operation_run_id = None
    service._THREAD_CTX.execution_id = None
    service._THREAD_CTX.route_attempt_no = None
    service._THREAD_CTX.step_instances = {}
    service._THREAD_CTX.progress_context = None
    try:
        from core.registration import debug as registration_debug

        debug_job = db.get_job(int(job_id)) or {}
        service._THREAD_CTX.debug_token = registration_debug.activate_for_job(debug_job)
    except Exception:
        logger.exception("[Job %s] 启动注册调试记录器失败；注册流程继续执行", job_id)
    try:
        from core.sms import provider as sms_provider

        job = db.get_job(int(job_id)) or {}
        sms_provider.set_sms_batch_context(str(job.get("batch_id") or f"job-{job_id}"))
    except Exception:
        logger.exception("[Job %s] 设置接码批次上下文失败", job_id)
    with service._STOP_LOCK:
        service._STOP_EVENTS.setdefault(int(job_id), threading.Event())
        service._ACTIVE_JOBS.add(int(job_id))
    from core.registration import progress_async

    progress_async.activate_async_progress(int(job_id))


def _deactivate_job(job_id: int) -> None:
    from core.registration import progress_async, service

    mark_execution_state("cleaning")
    try:
        progress_async.deactivate_async_progress(int(job_id), drop_running=True, timeout=5.0)
    except Exception:
        logger.exception("[Job %s] 排空异步注册进度队列失败", job_id)
    try:
        from core.registration import debug as registration_debug

        final_job = db.get_job(int(job_id)) or {}
        registration_debug.deactivate_for_job(
            getattr(service._THREAD_CTX, "debug_token", None),
            status=str(final_job.get("status") or ""),
        )
    except Exception:
        logger.exception("[Job %s] 收口注册调试记录器失败", job_id)
    with service._STOP_LOCK:
        service._STOP_EVENTS.pop(int(job_id), None)
        service._ACTIVE_JOBS.discard(int(job_id))
    try:
        delattr(service._THREAD_CTX, "job_id")
    except Exception:
        pass
    try:
        delattr(service._THREAD_CTX, "debug_token")
    except Exception:
        pass
    for attr in ("attempt_id", "run_id", "operation_run_id", "execution_id", "route_attempt_no", "step_instances", "progress_context"):
        try:
            delattr(service._THREAD_CTX, attr)
        except Exception:
            pass
    try:
        from core.sms import provider as sms_provider

        sms_provider.clear_sms_batch_context()
    except Exception:
        pass
    task_run_log.clear_current_context()


def is_job_worker_active(job_id: int) -> bool:
    """确认当前进程的原任务 worker 是否尚未完成收口。"""
    from core.registration import service

    with service._STOP_LOCK:
        return int(job_id) in service._ACTIVE_JOBS


def is_stop_requested(job_id: int | None = None) -> bool:
    from core.registration import service

    if job_id is None:
        job_id = getattr(service._THREAD_CTX, "job_id", None)
    if not job_id:
        return False
    with service._STOP_LOCK:
        ev = service._STOP_EVENTS.get(int(job_id))
        if ev and ev.is_set():
            return True
    job = db.get_job(int(job_id))
    return bool(job and job.get("status") in ("stopping", "stopped", "cancelled"))


def check_stop_requested() -> None:
    from core.registration import service

    job_id = getattr(service._THREAD_CTX, "job_id", None)
    if service.is_stop_requested(job_id):
        raise service.StopRequested(f"任务 #{job_id} 已被用户手动停止")


def registration_fact_context() -> dict[str, int | str | None]:
    """Expose the current B identifiers to registration drivers."""
    from core.registration import service

    return {
        "attempt_id": getattr(service._THREAD_CTX, "attempt_id", None),
        "run_id": getattr(service._THREAD_CTX, "run_id", None),
        "execution_id": getattr(service._THREAD_CTX, "execution_id", None),
        "job_id": getattr(service._THREAD_CTX, "job_id", None),
    }


_PROGRESS_CONTEXT_ATTRS = (
    "job_id", "attempt_id", "run_id", "operation_run_id", "execution_id",
    "route_attempt_no", "progress_context", "step_instances",
)


def snapshot_progress_thread_context() -> dict:
    """Capture the worker's progress context so a child reader thread can report."""
    from core.registration import service

    snapshot = {}
    for key in _PROGRESS_CONTEXT_ATTRS:
        value = getattr(service._THREAD_CTX, key, None)
        snapshot[key] = dict(value) if isinstance(value, dict) else value
    return snapshot


def adopt_progress_thread_context(snapshot: dict | None) -> None:
    """Apply a captured worker context to the current (reader) thread."""
    from core.registration import service

    if not isinstance(snapshot, dict):
        return
    for key in _PROGRESS_CONTEXT_ATTRS:
        if key not in snapshot:
            continue
        value = snapshot[key]
        setattr(service._THREAD_CTX, key, dict(value) if isinstance(value, dict) else value)
