"""注册任务非阻塞异步进度调度与写库去重合并队列。"""
from __future__ import annotations

from collections import deque
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
import logging
import threading
import time

logger = logging.getLogger("core.registration_service")

_TERMINAL_STATES = frozenset({"success", "failed", "skipped", "stopped"})
_SKIP_NON_FAILED_STAGES = frozenset({"bootstrap", "authenticate"})
_MAX_PROGRESS_WORKERS = 10


@dataclass(slots=True)
class _ProgressItem:
    job_id: int
    stage: str
    state: str
    detail: str | None
    route_attempt_no: int | None = None
    operation_run_id: int | None = None
    step_instance_id: str | None = None
    attempt_id: int | None = None
    run_id: int | None = None
    execution_id: str | None = None
    checkpoint: str | None = None


@dataclass
class _JobProgressQueue:
    idle: threading.Condition
    items: deque[_ProgressItem] = field(default_factory=deque)
    scheduled: bool = False
    active: bool = True
    last_state: dict[tuple[int, str], str] = field(default_factory=dict)
    emitted_checkpoints: set[tuple[int, str]] = field(default_factory=set)


_LOCK = threading.Lock()
_QUEUES: dict[int, _JobProgressQueue] = {}
_EXECUTOR: ThreadPoolExecutor | None = None


def should_skip_progress_write(stage: str, state: str) -> bool:
    """过滤非 UI 展示的中间噪声阶段，减少并发注册写库争抢。"""
    stage_key = str(stage or "").strip().lower()
    state_key = str(state or "running").strip().lower()
    return (stage_key in _SKIP_NON_FAILED_STAGES and state_key != "failed") or (
        stage_key == "token" and state_key == "running"
    )


def _get_executor_locked() -> ThreadPoolExecutor:
    global _EXECUTOR
    if _EXECUTOR is None:
        _EXECUTOR = ThreadPoolExecutor(
            max_workers=_MAX_PROGRESS_WORKERS,
            thread_name_prefix="reg-progress",
        )
    return _EXECUTOR


def _drop_queued_running_locked(queue: _JobProgressQueue) -> None:
    if queue.items:
        queue.items = deque(
            item for item in queue.items
            if item.state in _TERMINAL_STATES or item.checkpoint is not None
        )


def _wait_queue_idle_locked(queue: _JobProgressQueue, deadline: float) -> bool:
    while queue.items or queue.scheduled:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return False
        queue.idle.wait(timeout=remaining)
    return True


def _drain_job_queue(job_id: int) -> None:
    completed_normally = False
    try:
        while True:
            with _LOCK:
                queue = _QUEUES.get(job_id)
                if queue is None:
                    completed_normally = True
                    return
                if not queue.items:
                    queue.scheduled = False
                    queue.idle.notify_all()
                    if not queue.active:
                        _QUEUES.pop(job_id, None)
                    completed_normally = True
                    return
                item = queue.items.popleft()
            try:
                from core.registration.job_progress import _execute_progress_write

                _execute_progress_write(item, sync_projection=False)
            except Exception:
                logger.exception(
                    "[Job %s] 异步写入注册进度失败: stage=%s state=%s",
                    job_id, item.stage, item.state,
                )
    finally:
        if not completed_normally:
            with _LOCK:
                queue = _QUEUES.get(job_id)
                if queue is not None:
                    queue.scheduled = False
                    queue.idle.notify_all()
                    if not queue.active and not queue.items:
                        _QUEUES.pop(job_id, None)


def activate_async_progress(job_id: int) -> None:
    """为当前工作线程激活的非阻塞进度写入准备独立串行队列。"""
    jid = int(job_id)
    with _LOCK:
        existing = _QUEUES.get(jid)
        if existing is not None:
            existing.items.clear()
            existing.active = True
            existing.last_state.clear()
            existing.emitted_checkpoints.clear()
            return
        _QUEUES[jid] = _JobProgressQueue(idle=threading.Condition(_LOCK))


def is_job_async(job_id: int) -> bool:
    with _LOCK:
        queue = _QUEUES.get(int(job_id))
        return bool(queue is not None and queue.active)


def enqueue_progress(item: _ProgressItem) -> bool:
    """对同阶段重复上报去重、合并过时队列项并立即返回，不阻塞主流程。"""
    jid = int(item.job_id)
    stage_key = str(item.stage or "").strip().lower()
    state_key = str(item.state or "running").strip().lower()
    route_key = int(item.route_attempt_no or 1)
    with _LOCK:
        queue = _QUEUES.get(jid)
        if queue is None or not queue.active:
            return False
        if should_skip_progress_write(stage_key, state_key):
            return True
        cp = item.checkpoint
        if cp is not None and (route_key, cp) in queue.emitted_checkpoints:
            cp = None
        state_scope = (route_key, stage_key)
        if state_key == "running" and queue.last_state.get(state_scope) == "running" and cp is None:
            return True
        if cp is not None:
            queue.emitted_checkpoints.add((route_key, cp))
        queue.last_state[state_scope] = state_key
        queued = replace(item, stage=stage_key, state=state_key, checkpoint=cp)
        if state_key == "running" and queue.items and queue.items[-1].state == "running":
            tail = queue.items[-1]
            tail_route = int(tail.route_attempt_no or 1)
            if tail_route == route_key and tail.stage == stage_key:
                if tail.checkpoint is not None and queued.checkpoint is None:
                    queued = replace(queued, checkpoint=tail.checkpoint)
                queue.items[-1] = queued
            elif tail.checkpoint is None and queued.checkpoint is None:
                queue.items[-1] = queued
            else:
                queue.items.append(queued)
        else:
            queue.items.append(queued)
        if not queue.scheduled:
            queue.scheduled = True
            _get_executor_locked().submit(_drain_job_queue, jid)
        return True


def flush_job_progress(job_id: int, *, drop_running: bool = False, timeout: float = 5.0) -> bool:
    """在读取进度或写入终态前等待该任务队列排空。"""
    jid = int(job_id)
    deadline = time.monotonic() + max(0.0, float(timeout))
    with _LOCK:
        queue = _QUEUES.get(jid)
        if queue is None:
            return True
        if drop_running:
            _drop_queued_running_locked(queue)
        return _wait_queue_idle_locked(queue, deadline)


def deactivate_async_progress(job_id: int, *, drop_running: bool = False, timeout: float = 5.0) -> bool:
    """关闭该任务的异步队列并排空已入队项。"""
    jid = int(job_id)
    deadline = time.monotonic() + max(0.0, float(timeout))
    with _LOCK:
        queue = _QUEUES.get(jid)
        if queue is None:
            return True
        queue.active = False
        if drop_running:
            _drop_queued_running_locked(queue)
        drained = _wait_queue_idle_locked(queue, deadline)
        if drained:
            _QUEUES.pop(jid, None)
        return drained


def shutdown_progress_executor(*, wait: bool = True, timeout: float = 3.0) -> bool:
    """关闭全局异步进度线程池；仅在排空后置空，保留未完任务的幂等收尾。"""
    global _EXECUTOR
    drained = True
    deadline = time.monotonic() + max(0.0, float(timeout))
    with _LOCK:
        queues = list(_QUEUES.values())
        for queue in queues:
            _drop_queued_running_locked(queue)
        if wait:
            for queue in queues:
                if not _wait_queue_idle_locked(queue, deadline):
                    drained = False
        executor, _EXECUTOR = _EXECUTOR, None
    if executor is not None:
        executor.shutdown(wait=wait)
    return drained
