"""注册任务的本地执行器、批次默认额度和运行状态。"""

import threading
from typing import Any

from core.operations.executor import AccountOperationExecutor


# workers 只保留批次默认值，执行承载与业务许可分别管理。
_DEFAULT_MAX_WORKERS = 4
_MIN_MAX_WORKERS = 1
_executor: AccountOperationExecutor | None = None
_executor_workers = _DEFAULT_MAX_WORKERS
_executor_lock = threading.RLock()


def validate_registration_workers(value: Any) -> int:
    """批次并发按正整数原值保存，由配置中的全局、驱动和批次额度共同裁决。"""
    if isinstance(value, str):
        value = value.strip()
        if not value.isascii() or not value.isdigit():
            raise ValueError("workers 必须为正整数")
        value = int(value)
    if type(value) is not int or value < _MIN_MAX_WORKERS:
        raise ValueError("workers 必须为正整数")
    return value


def _normalize_workers(max_workers: int | None) -> int:
    if max_workers is None:
        return _DEFAULT_MAX_WORKERS
    return validate_registration_workers(max_workers)


def _registration_worker_capacity() -> int:
    from core.operations.executor import configured_workers

    return configured_workers()


def get_executor(max_workers: int | None = None) -> AccountOperationExecutor:
    """返回按需承载已获准任务的执行器；批次 workers 不再重建业务预算。"""
    from core.runtime.execution_access import require_execution_component
    require_execution_component()
    global _executor, _executor_workers
    with _executor_lock:
        if max_workers is not None:
            _executor_workers = _normalize_workers(max_workers)
        if _executor is None:
            _executor = AccountOperationExecutor(
                _registration_worker_capacity, thread_name_prefix="reg-worker",
            )
    return _executor


def configure_submission_workers(max_workers: int | None = None) -> int:
    """Freeze requested batch concurrency without creating an execution carrier."""
    global _executor_workers
    with _executor_lock:
        if max_workers is not None:
            _executor_workers = _normalize_workers(max_workers)
        return _executor_workers


def get_executor_workers() -> int:
    """新批次请求的默认并发数；实际执行仍受共享许可限制。"""
    with _executor_lock:
        return _executor_workers


def registration_executor_status() -> dict:
    """Local counters only; status cannot create the lazy executor or read DB."""
    with _executor_lock:
        executor = _executor
    if executor is None:
        return {"accepted": 0, "active": 0, "generation": 0,
                "retired_pools": 0, "current_pool_workers": None}
    return executor.runtime_status()


def shutdown_executor(wait: bool = True) -> None:
    from core.registration import progress_async

    global _executor
    with _executor_lock:
        executor, _executor = _executor, None
    if executor is not None:
        executor.shutdown(wait=wait)
    progress_async.shutdown_progress_executor(wait=wait)


def close_runtime_executor(timeout: float = 3.0) -> bool:
    """Retain a managed executor until its real thread teardown succeeds."""
    from core.registration import progress_async

    global _executor
    with _executor_lock:
        executor = _executor
    if executor is not None:
        if not executor.close_runtime(timeout=timeout):
            return False
        with _executor_lock:
            if _executor is not executor:
                return False
            _executor = None
    return progress_async.shutdown_progress_executor(wait=True, timeout=timeout)
