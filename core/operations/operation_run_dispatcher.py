"""扫描持久 Run 队列并管理唯一派发线程。"""
from __future__ import annotations

import logging
import threading
import time

logger = logging.getLogger("core.operations.task_gateway")

_RUN_DISPATCHED: set[int] = set()
_RUN_DISPATCH_LOCK = threading.RLock()
_RUN_DISPATCH_WAKE = threading.Event()
_RUN_DISPATCH_STOP = threading.Event()
_RUN_DISPATCH_THREAD: threading.Thread | None = None
_RUN_DISPATCH_INTERVAL_SECONDS = 0.5
_RUN_DISPATCH_BATCH_SIZE = 32
_RUNTIME_RECOVERY_INTERVAL_SECONDS = 60.0
_LAST_RUNTIME_RECOVERY_AT = 0.0


def reserve_dispatch(run_id: int) -> bool:
    """Reserve a run for either direct submit or the persistent scanner."""
    with _RUN_DISPATCH_LOCK:
        value = int(run_id)
        if value in _RUN_DISPATCHED:
            return False
        _RUN_DISPATCHED.add(value)
        return True


def _forget_dispatch(run_id: int) -> None:
    with _RUN_DISPATCH_LOCK:
        _RUN_DISPATCHED.discard(int(run_id))


def release_dispatch(run_id: int) -> None:
    _forget_dispatch(run_id)
    _RUN_DISPATCH_WAKE.set()


def dispatch_registered_once(*, limit: int | None = None) -> int:
    """所有类型共享持久公平游标、数据库业务预算与账号任务承载。"""
    from core.operations import task_gateway as gateway
    from core.operations import managed_admission_recovery as recovery

    from core.runtime.execution_access import scoped_claim_allowed
    recovery.resolve_pending()
    if not scoped_claim_allowed():
        return 0
    handlers, capacity_handlers = gateway._run_handler_snapshot()
    if not handlers:
        return 0
    return _dispatch_registered_group(handlers, capacity_handlers, None, limit=limit)


def _dispatch_registered_group(handlers, capacity_handlers, pool, *, limit: int | None = None) -> int:
    from core.operations import task_gateway as gateway

    from core.operations.executor import ScopedClaimWork
    from core.operations.execution_context import ExecutionContext
    from core.runtime.execution_access import scoped_claim_allowed

    # 每轮只读一次承载配置；最终许可和try_submit仍在实际提交时校验。
    selected_pool = pool if pool is not None else gateway._executor()
    available_slots = selected_pool.available_slots()
    slots = available_slots
    source_systems: set[str] = set()
    accepts_all_sources = False
    for _handler, allowed_sources in handlers.values():
        if allowed_sources is None:
            accepts_all_sources = True
            break
        source_systems.update(allowed_sources)
    if not accepts_all_sources and not source_systems:
        return 0
    requested_limit = int(limit or (_RUN_DISPATCH_BATCH_SIZE * 2))
    scan_limit = max(1,slots,min(5000,requested_limit))
    try:
        runs = gateway._operation().list_dispatchable_runs(
            limit=scan_limit,
            task_types=tuple(handlers),
            source_systems=None if accepts_all_sources else tuple(sorted(source_systems)),
        )
    except (AttributeError, TypeError):
        # Compatibility with an older storage wrapper during a rolling update.
        try:
            runs = gateway._operation().list_queued_runs(limit=scan_limit)
        except AttributeError:
            runs = []
    from core.operations.concurrency import order_dispatch_candidates

    runs = order_dispatch_candidates(runs)
    from core.operations.operation_dispatch_budget import DispatchBudget

    budget = DispatchBudget.read() if runs and available_slots > 0 else None
    submitted = 0
    waiting_observations = []
    from core.operations.operation_dispatch_batch import ManagedDispatchClaims

    grouped = ManagedDispatchClaims(runs, handlers, capacity_handlers, budget)
    try:
        for position, run in enumerate(runs):
            task_type = str(run.get("task_type") or "")
            entry = handlers.get(task_type)
            if entry is None:
                continue
            handler, allowed_sources = entry
            source_system = str(run.get("source_system") or "")
            if allowed_sources is not None and source_system not in allowed_sources:
                continue
            prepared = grouped.contains(run)
            if available_slots <= 0:
                if prepared:
                    grouped.discard(run)
                waiting_observations.append(run)
                continue
            if not prepared and budget is not None and not budget.available(run):
                waiting_observations.append(run)
                continue
            if submitted >= slots:
                continue
            # 前一个回调或回滚可能刚关闭门禁，不能再用本轮开始时的状态领取。
            if not scoped_claim_allowed():
                break
            if not prepared and not reserve_dispatch(int(run["id"])):
                continue
            try:
                admission = grouped.claim(position, available_slots)
            except BaseException as error:
                release_dispatch(int(run["id"]))
                if not isinstance(error, Exception):
                    raise
                logger.exception("业务准入失败，任务保留排队：run_id=%s", run.get("id"))
                continue
            if not admission.admitted:
                # 未认领就没有空出的许可。只撤销本地预留，避免锁忙或满额时反复自唤醒。
                _forget_dispatch(int(run["id"]))
                continue
            execution = admission.context
            if budget is not None:
                budget.admitted(execution)
            try:
                def start(run_id, execution=execution, handler=handler):
                    return gateway.execute_admitted(execution, lambda: handler(run_id))

                work = (ScopedClaimWork.for_execution(start, execution)
                        if type(execution) is ExecutionContext and execution.settlement_ticket else ScopedClaimWork(start))
                future = selected_pool.try_submit(work, int(run["id"]))
            except Exception:
                release_dispatch(int(run["id"]))
                gateway.rollback_admission(execution)
                logger.exception("提交 durable operation 失败：run_id=%s", run.get("id"))
                continue
            if future is None:
                release_dispatch(int(run["id"]))
                gateway.rollback_admission(execution)
                if not scoped_claim_allowed():
                    break
                # 短暂拒收后继续检查候选；真正满载时只观察等待原因。
                available_slots = min(available_slots, selected_pool.available_slots())
                continue
            submitted += 1
            available_slots -= 1
            try:
                def completed(_completed, *, run_id=int(run["id"]), execution=execution):
                    release_dispatch(run_id)
                    if _completed is not None and _completed.cancelled():
                        gateway.rollback_admission(execution, reason="submission_cancelled")
                    elif not (type(execution) is ExecutionContext and execution.settlement_ticket
                              and getattr(execution, "_gateway_exit_handed_off", False) is True):
                        gateway._handoff_execution(execution, reason="future_completed")

                future.add_done_callback(completed)
            except Exception:
                release_dispatch(int(run["id"]))
    finally:
        grouped.close()
    if waiting_observations:
        try:
            gateway.observe_operation_runs(waiting_observations,capacity_handlers)
        except Exception:
            logger.exception("等待原因集合观察暂不可用，任务继续排队：count=%s", len(waiting_observations))
    return submitted


def notify_dispatch() -> None:
    """Wake the durable task dispatcher after a new run is persisted."""
    _RUN_DISPATCH_WAKE.set()


def _recover_stale_runtime_runs_if_due(*, now: float | None = None) -> int:
    """周期性收口失去 worker 的 Run；节流状态仍由唯一 dispatcher 持有。"""
    global _LAST_RUNTIME_RECOVERY_AT
    current = time.monotonic() if now is None else float(now)
    with _RUN_DISPATCH_LOCK:
        if current - _LAST_RUNTIME_RECOVERY_AT < _RUNTIME_RECOVERY_INTERVAL_SECONDS:
            return 0
        _LAST_RUNTIME_RECOVERY_AT = current
    from core.operations import reconciliation

    return reconciliation.recover_stale_runtime_runs(logger)


def _run_dispatch_loop() -> None:
    from core.operations import task_gateway as gateway

    from core.runtime.execution_access import execution_allowed
    while not _RUN_DISPATCH_STOP.is_set():
        try:
            if execution_allowed():
                _recover_stale_runtime_runs_if_due()
            submitted = gateway.dispatch_registered_once()
        except Exception:
            submitted = 0
            logger.exception("scheduler_store_unavailable：本轮暂停新准入，保留持久队列")
        if submitted:
            continue
        _RUN_DISPATCH_WAKE.wait(_RUN_DISPATCH_INTERVAL_SECONDS)
        _RUN_DISPATCH_WAKE.clear()


def start_dispatcher(*, interval_seconds: float = 0.5, batch_size: int = 32) -> bool:
    """Start the shared task-type dispatcher for durable operation runs."""
    from core.runtime.execution_access import component_start_allowed
    if not component_start_allowed():
        return False
    global _RUN_DISPATCH_THREAD, _RUN_DISPATCH_INTERVAL_SECONDS, _RUN_DISPATCH_BATCH_SIZE
    with _RUN_DISPATCH_LOCK:
        _RUN_DISPATCH_INTERVAL_SECONDS = max(0.05, min(30.0, float(interval_seconds)))
        _RUN_DISPATCH_BATCH_SIZE = max(1, min(500, int(batch_size)))
        if _RUN_DISPATCH_THREAD is not None and _RUN_DISPATCH_THREAD.is_alive():
            _RUN_DISPATCH_WAKE.set()
            return False
        _RUN_DISPATCH_STOP.clear()
        _RUN_DISPATCH_WAKE.set()
        _RUN_DISPATCH_THREAD = threading.Thread(
            target=_run_dispatch_loop,
            name="operation-task-dispatcher",
            daemon=True,
        )
        _RUN_DISPATCH_THREAD.start()
        return True


def stop_dispatcher(*, timeout: float = 2.0) -> bool:
    global _RUN_DISPATCH_THREAD
    with _RUN_DISPATCH_LOCK:
        thread = _RUN_DISPATCH_THREAD
        if thread is None:
            return True
        _RUN_DISPATCH_STOP.set()
        _RUN_DISPATCH_WAKE.set()
    thread.join(max(0.0, float(timeout)))
    with _RUN_DISPATCH_LOCK:
        if _RUN_DISPATCH_THREAD is thread and not thread.is_alive():
            _RUN_DISPATCH_THREAD = None
    return not thread.is_alive()


def dispatcher_status() -> dict[str, object]:
    from core.operations import task_gateway as gateway

    with _RUN_DISPATCH_LOCK:
        thread = _RUN_DISPATCH_THREAD
        return {
            "started": thread is not None,
            "alive": bool(thread and thread.is_alive()),
            "name": thread.name if thread is not None else None,
            "dispatched_runs": len(_RUN_DISPATCHED),
            "registered_task_types": gateway.registered_dispatch_types(),
        }
