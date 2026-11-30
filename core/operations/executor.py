# -*- coding: utf-8 -*-
"""业务线程承载；业务容量唯一由 PostgreSQL 执行许可裁决。"""
from __future__ import annotations

import threading
import logging
import time
from contextlib import contextmanager
from contextvars import ContextVar
from concurrent.futures import Future, ThreadPoolExecutor
from functools import partial
from typing import Any, Callable


_MIN_WORKERS = 1
_LOG_SCOPE = ContextVar("operation_log_scope", default=None)


class ScopedClaimWork(partial):
    """回调进入业务前必须经过带账号及资源范围检查的许可入口。"""


@contextmanager
def operation_log_context(context: Any, *, stage: str = "runtime"):
    """把 native operation 当前线程的普通 logger 接入对应 Run 日志。

    handler 按线程过滤，ContextVar 在 scope 退出时恢复；因此共享 executor
    的线程复用和内部 daemon 线程都不会串写另一个任务的阶段。
    """
    run = getattr(context, "run", {})
    log_file = run.get("log_file") if isinstance(run, dict) else None
    if not log_file:
        yield
        return
    from core.operations import run_log as task_run_log

    task_id = getattr(context, "task_id", None)
    run_id = getattr(context, "run_id", None)
    identity = (task_id, run_id, str(log_file))
    if _LOG_SCOPE.get() == identity:
        yield
        return
    handler = task_run_log.TaskRunLogHandler(
        str(log_file), task_id=task_id, run_id=run_id, stage=stage,
    )
    handler.setLevel(logging.DEBUG)
    thread_id = threading.get_ident()
    handler.addFilter(lambda record: record.thread == thread_id)
    root_logger = logging.getLogger()
    root_logger.addHandler(handler)
    scope_token = _LOG_SCOPE.set(identity)
    try:
        with task_run_log.stage_context(stage, task_id=task_id, run_id=run_id, identifier_namespace="operation"):
            yield
    finally:
        _LOG_SCOPE.reset(scope_token)
        root_logger.removeHandler(handler)
        handler.close()


def configured_workers() -> int:
    """本地承载容量跟随全局策略，不再存在账号任务公共隐藏预算。"""
    from config import concurrency as cfg
    from core.storage import postgres

    if postgres.enabled():
        from core.operations.concurrency import _policy

        with postgres.connect() as conn:
            values, _revision, _migration_required = _policy(conn)
        return values["GLOBAL_TASK_WORKERS"]

    try:
        value = int(getattr(cfg, "GLOBAL_TASK_WORKERS", 3) or 3)
    except (TypeError, ValueError):
        value = 3
    return max(_MIN_WORKERS, value)


def configured_extract_workers() -> int:
    """提链保留线程隔离，与账号、注册共用数据库业务预算。"""
    return configured_workers()


class AccountOperationExecutor:
    """A lazily-created operation pool with one process-wide budget.

    A worker-count reload deliberately leaves already accepted work on the old
    pool.  That is useful for draining a batch, but it means the pool generation
    is not the concurrency boundary.  ``_accepted`` and ``_active`` therefore
    live on this object, outside the individual ``ThreadPoolExecutor`` objects,
    so an old and a new generation still share one budget.
    """

    def __init__(self, worker_provider: Callable[[], int] | None = None, *,
                 thread_name_prefix: str = "account-op") -> None:
        self._worker_provider = worker_provider
        self._thread_name_prefix = thread_name_prefix
        self._lock = threading.RLock()
        self._condition = threading.Condition(self._lock)
        self._executor: ThreadPoolExecutor | None = None
        self._workers: int | None = None
        self._generation = 0
        self._retired: list[ThreadPoolExecutor] = []
        self._budget_limit: int | None = None
        self._accepted = 0
        self._active = 0
        self._runtime_closed = False
        self._closing_pools: list[ThreadPoolExecutor] = []

    def _refresh_budget_locked(self, requested: int | None = None) -> int:
        # 配置读取可能访问 PostgreSQL，必须由调用方在 condition 锁外完成。
        value = (self._budget_limit or _MIN_WORKERS) if requested is None else int(requested)
        value = max(_MIN_WORKERS, value)
        if self._budget_limit != value:
            self._budget_limit = value
            self._condition.notify_all()
        return value

    def _release_cancelled_submission(self) -> None:
        with self._condition:
            if self._accepted > 0:
                self._accepted -= 1
            self._condition.notify_all()

    def _run_with_budget(self, fn: Callable[..., Any], args: tuple[Any, ...], kwargs: dict[str, Any]) -> Any:
        """Gate execution, not queue insertion, on the shared generation budget."""
        with self._condition:
            limit = self._refresh_budget_locked()
            while self._active >= limit:
                self._condition.wait(timeout=0.25)
                limit = self._refresh_budget_locked()
            self._active += 1
        try:
            return fn(*args, **kwargs)
        finally:
            with self._condition:
                self._active -= 1
                if self._accepted > 0:
                    self._accepted -= 1
                self._condition.notify_all()

    def _current_executor(self) -> ThreadPoolExecutor:
        from core.runtime.execution_access import require_execution_component
        require_execution_component()
        requested = self.workers()
        with self._condition:
            if self._runtime_closed:
                raise RuntimeError("runtime_executor_closed")
            self._refresh_budget_locked(requested)
            if self._executor is None or requested != self._workers:
                old = self._executor
                if old is not None:
                    # Do not cancel queued account work. The new setting
                    # applies to newly submitted work while the old pool
                    # drains its already accepted tasks.
                    old.shutdown(wait=False, cancel_futures=False)
                    self._retired.append(old)
                self._generation += 1
                self._workers = requested
                self._executor = ThreadPoolExecutor(
                    max_workers=requested,
                    thread_name_prefix=f"{self._thread_name_prefix}-{self._generation}",
                )
            return self._executor

    def submit(
        self,
        fn: Callable[..., Any],
        /,
        *args: Any,
        **kwargs: Any,
    ) -> Future:
        from core.runtime.execution_access import execution_allowed
        if not execution_allowed():
            raise RuntimeError("runtime_not_ready")
        executor = self._current_executor()
        with self._condition:
            self._accepted += 1
        try:
            future = executor.submit(self._run_with_budget, fn, args, kwargs)
        except Exception:
            self._release_cancelled_submission()
            raise
        # ``cancel_futures=False`` is intentional for pool rotation, but a
        # caller may still cancel a Future explicitly.  Do not leave that
        # cancelled item consuming the global budget forever.
        try:
            future.add_done_callback(
                lambda completed: self._release_cancelled_submission()
                if completed.cancelled() else None
            )
        except AttributeError:
            # Small test doubles and compatible executors need only implement
            # submit; the real concurrent.futures Future has the callback API.
            pass
        return future

    def try_submit(
        self,
        fn: Callable[..., Any],
        /,
        *args: Any,
        **kwargs: Any,
    ) -> Future | None:
        """Submit only when a global budget slot is available.

        Durable dispatchers use this non-blocking boundary after claiming a
        queue row.  Returning ``None`` lets the caller put that row back into
        its durable ready/queued state instead of growing an unbounded
        executor backlog or waiting while holding an account lease.
        """
        from core.runtime.execution_access import execution_allowed, scoped_claim_allowed
        allowed = scoped_claim_allowed if isinstance(fn, ScopedClaimWork) else execution_allowed
        if not allowed():
            return None
        executor = self._current_executor()
        with self._condition:
            limit = self._refresh_budget_locked()
            if self._accepted >= limit:
                return None
            self._accepted += 1
        try:
            future = executor.submit(self._run_with_budget, fn, args, kwargs)
        except Exception:
            self._release_cancelled_submission()
            raise
        try:
            future.add_done_callback(
                lambda completed: self._release_cancelled_submission()
                if completed.cancelled() else None
            )
        except AttributeError:
            pass
        return future

    def workers(self) -> int:
        return (self._worker_provider or configured_workers)()

    def available_slots(self) -> int:
        """Return slots not already accepted by any pool generation."""
        requested = self.workers()
        with self._condition:
            limit = self._refresh_budget_locked(requested)
            return max(0, limit - self._accepted)

    def status(self) -> dict[str, int | None]:
        """Expose non-sensitive runtime counters for health/readiness views."""
        requested = self.workers()
        with self._condition:
            limit = self._refresh_budget_locked(requested)
            return {
                "configured_workers": requested,
                "budget": limit,
                "accepted": self._accepted,
                "active": self._active,
                "available": max(0, limit - self._accepted),
                "generation": self._generation,
                "retired_pools": len(self._retired),
                "current_pool_workers": self._workers,
            }

    def runtime_status(self) -> dict[str, int | None]:
        """Local lifecycle facts; never reads policy or creates a thread pool."""
        with self._condition:
            return {
                "accepted": self._accepted, "active": self._active,
                "generation": self._generation, "retired_pools": len(self._retired),
                "current_pool_workers": self._workers,
            }

    def shutdown(self, wait: bool = True) -> None:
        with self._condition:
            executors: list[ThreadPoolExecutor] = []
            if self._executor is not None:
                executors.append(self._executor)
                self._executor = None
            executors.extend(self._retired)
            self._retired.clear()
            self._workers = None
            self._condition.notify_all()
        for executor in executors:
            executor.shutdown(wait=wait, cancel_futures=False)

    def close_runtime(self, timeout: float = 3.0) -> bool:
        """Close an idle managed carrier and prove its threads have exited."""
        deadline = time.monotonic() + max(0.0, float(timeout))
        if not self._condition.acquire(timeout=max(0.0, deadline - time.monotonic())):
            return False
        try:
            if self._accepted or self._active:
                return False
            self._runtime_closed = True
            pools = [*self._retired]
            if self._executor is not None:
                pools.append(self._executor)
            self._closing_pools.extend(pool for pool in pools if pool not in self._closing_pools)
            self._retired.clear()
            self._executor = None
            self._workers = None
            retained = tuple(self._closing_pools)
        finally:
            self._condition.release()
        for pool in retained:
            pool.shutdown(wait=False, cancel_futures=False)
        for pool in retained:
            for thread in tuple(pool._threads):
                if thread is threading.current_thread():
                    return False
                thread.join(max(0.0, deadline - time.monotonic()))
        with self._condition:
            self._closing_pools[:] = [
                pool for pool in self._closing_pools
                if any(thread.is_alive() for thread in pool._threads)
            ]
            return not self._closing_pools


executor = AccountOperationExecutor()
extract_executor = AccountOperationExecutor(configured_extract_workers, thread_name_prefix="extract-link")


__all__ = ["AccountOperationExecutor", "configured_workers", "configured_extract_workers", "executor", "extract_executor", "operation_log_context"]
