"""等待注册任务的扫描、提交、唤醒与停止。"""

import logging
import threading

from core.registration import local_executor
from core.registration.completed_jobs import close_jobs_for_completed_account_tasks


logger = logging.getLogger("core.registration_service")

_DISPATCH_LOCK = threading.RLock()
_DISPATCH_PASS_LOCK = threading.Lock()
_DISPATCH_STOP = threading.Event()
_DISPATCH_WAKE = threading.Event()
_DISPATCH_THREAD: threading.Thread | None = None
_DISPATCHING_JOBS: dict[int, dict] = {}
_DISPATCH_INTERVAL = 0.5


def dispatcher_status() -> dict:
    with _DISPATCH_LOCK:
        return {"started": _DISPATCH_THREAD is not None,
                "alive": bool(_DISPATCH_THREAD and _DISPATCH_THREAD.is_alive()),
                "stopping": _DISPATCH_STOP.is_set(), "in_flight": len(_DISPATCHING_JOBS)}


def dispatch_pending_once() -> int:
    """先只读筛选剩余业务容量，再提交候选；原子认领仍在 worker 内完成。"""
    from core.registration.admission import dispatch_candidates, pending_jobs

    from core.operations.executor import ScopedClaimWork
    from core.runtime.execution_access import scoped_claim_allowed
    if not scoped_claim_allowed():
        return 0
    if not _DISPATCH_PASS_LOCK.acquire(blocking=False):
        return 0
    try:
        from core.registration.service import _execute_queued_job

        pool = local_executor.get_executor()
        slots = pool.available_slots()
        if slots <= 0:
            return 0
        jobs = pending_jobs(for_dispatch=True)
        if not jobs:
            return 0
        with _DISPATCH_LOCK:
            in_flight = list(_DISPATCHING_JOBS.values())
        candidates = dispatch_candidates(jobs, in_flight=in_flight, limit=slots)
        submitted = 0
        for job in candidates:
            job_id = int(job["id"])
            with _DISPATCH_LOCK:
                _DISPATCHING_JOBS[job_id] = job
            try:
                future = pool.try_submit(ScopedClaimWork(_execute_queued_job), job)
            except Exception:
                with _DISPATCH_LOCK:
                    _DISPATCHING_JOBS.pop(job_id, None)
                logger.exception("[Service] executor_submit_failed：注册任务 #%s 保留排队", job_id)
                continue
            if future is None:
                with _DISPATCH_LOCK:
                    _DISPATCHING_JOBS.pop(job_id, None)
                break
            submitted += 1

            def finished(completed, source_id=job_id):
                with _DISPATCH_LOCK:
                    _DISPATCHING_JOBS.pop(source_id, None)
                try:
                    completed.result()
                except Exception:
                    logger.exception("[Service] 注册调度异常：任务 #%s", source_id)

            future.add_done_callback(finished)
        return submitted
    finally:
        _DISPATCH_PASS_LOCK.release()


def notify_dispatch() -> None:
    _DISPATCH_WAKE.set()


def start_dispatcher(*, interval_seconds: float = 0.5) -> bool:
    """恢复阶段结束后启动扫描；不为历史 interrupted 任务创建新注册。"""
    from core.runtime.execution_access import component_start_allowed
    if not component_start_allowed():
        return False
    global _DISPATCH_THREAD, _DISPATCH_INTERVAL
    with _DISPATCH_LOCK:
        if _DISPATCH_THREAD is not None and _DISPATCH_THREAD.is_alive():
            notify_dispatch()
            return False
        _DISPATCH_INTERVAL = max(0.05, float(interval_seconds))
        _DISPATCH_STOP.clear()

        def loop():
            ticks = 0
            while not _DISPATCH_STOP.is_set():
                _DISPATCH_WAKE.clear()
                try:
                    dispatch_pending_once()
                except Exception:
                    logger.exception("[Service] scheduler_store_unavailable：暂停本轮注册准入")
                ticks += 1
                if ticks % 60 == 0:
                    try:
                        from core.storage import registration as registration_store

                        registration_store.close_jobs_for_interrupted_runs()
                        registration_store.close_stuck_running_jobs()
                        close_jobs_for_completed_account_tasks()
                    except Exception:
                        logger.exception("[Service] 收口中断任务行失败")
                    try:
                        from core.registration import auto_retry

                        auto_retry.run_once()
                    except Exception:
                        logger.exception("[Service] 自动重试扫描失败")
                _DISPATCH_WAKE.wait(_DISPATCH_INTERVAL)

        _DISPATCH_THREAD = threading.Thread(target=loop, name="registration-dispatcher", daemon=True)
        _DISPATCH_THREAD.start()
        return True


def stop_dispatcher(*, timeout: float = 2.0) -> bool:
    _DISPATCH_STOP.set()
    _DISPATCH_WAKE.set()
    with _DISPATCH_LOCK:
        thread = _DISPATCH_THREAD
    if thread is not None and thread is not threading.current_thread():
        thread.join(timeout=max(0, timeout))
    return thread is None or not thread.is_alive()
