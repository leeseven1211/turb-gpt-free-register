"""持续领取已就绪依赖，并移交给共享账号任务执行器。"""
from __future__ import annotations

import logging
import threading
from collections.abc import Callable, Mapping
from typing import Any

logger = logging.getLogger("core.operations.task_gateway")

# A dependency has exactly one claim owner: the persistent scanner below. The
# installed callback only submits the already-claimed row to the shared
# account-operation budget; it must not claim the row again.
_DEPENDENCY_HANDLER: Callable[[dict], Any] | None = None
_DEPENDENCY_HANDLER_LOCK = threading.RLock()
_DEPENDENCY_WAKE = threading.Event()
_DEPENDENCY_STOP = threading.Event()
_DEPENDENCY_THREAD: threading.Thread | None = None
_DEPENDENCY_LOCK = threading.RLock()
_DEPENDENCY_INTERVAL_SECONDS = 0.5
_DEPENDENCY_BATCH_SIZE = 32

def register_task_dependency(**kwargs: Any) -> dict:
    """Persist a handoff between legacy and native task IDs."""
    from core.operations import task_gateway as gateway

    return gateway._operation().register_task_dependency(**kwargs)


def _mark_dependency_ready(**kwargs: Any) -> None:
    from core.operations import task_gateway as gateway

    try:
        ready = gateway._operation().mark_task_dependency_ready(**kwargs)
    except Exception:
        logger.exception(
            "更新账号任务父子依赖失败：child=%s:%s",
            kwargs.get("child_source_system"), kwargs.get("child_source_id"),
        )
        return
    if ready:
        # Wake the one persistent claim owner.  Do not invoke a callback on
        # the child worker stack and do not claim rows in this notification
        # path.
        gateway.notify_dependency_ready(ready[0])


def set_dependency_ready_handler(handler: Callable[[dict], Any] | None) -> None:
    """Install the continuation submission hook used by the WebUI runtime."""
    global _DEPENDENCY_HANDLER
    with _DEPENDENCY_HANDLER_LOCK:
        _DEPENDENCY_HANDLER = handler
    _DEPENDENCY_WAKE.set()


def _dependency_handler() -> Callable[[dict], Any] | None:
    with _DEPENDENCY_HANDLER_LOCK:
        return _DEPENDENCY_HANDLER


def _dependency_tick() -> int:
    from core.operations import task_gateway as gateway

    from core.runtime.execution_access import execution_allowed
    if not execution_allowed():
        return 0
    handler = _dependency_handler()
    if handler is None:
        return 0
    # Do not claim a large ready backlog while the shared account-operation
    # budget is already full. The callback still rechecks the budget because
    # another producer can win the race between this snapshot and submit.
    claimed_count = 0
    try:
        slots = gateway._executor().available_slots()
        if slots <= 0:
            return 0
        candidates = gateway._operation().list_ready_task_dependencies(
            limit=min(_DEPENDENCY_BATCH_SIZE, slots),
            initialize=False,
        )
        for candidate in candidates:
            # This is the only claim site in the process. A second process can
            # race safely because the SQL update is a ready->running CAS.
            from core.operations import concurrency

            dependency_id = int(candidate.get("id") or 0)
            payload = candidate.get("payload") if isinstance(candidate.get("payload"), Mapping) else {}
            account_id = payload.get("account_id")
            admission = concurrency.try_admit_and_claim(
                execution_key=f"operation_dependency:{dependency_id}", task_type="account_setup_retry",
                claim=lambda conn, execution_id, dependency_id=dependency_id: conn.claim_dependency(
                    dependency_id, initialize=False, repository=gateway._operation(),
                ),
                metadata={key: candidate.get(key) for key in ("parent_source_system", "parent_source_id")},
                extra_scopes=[{"kind": "account", "key": f"{int(account_id)}:openai_interactive", "limit": 1}]
                if account_id else [],
            )
            if not admission.admitted:
                continue
            claimed = dict(admission.context.claimed_run)
            claimed["_execution_context"] = admission.context
            if not execution_allowed():
                gateway.rollback_admission(admission.context, reason="runtime_execution_paused")
                continue
            claimed_count += 1
            try:
                # The callback is a non-blocking executor submission boundary.
                # It must return the row to ready itself when the shared budget
                # is full.
                handler(dict(claimed))
            except Exception as exc:
                logger.exception(
                    "提交父任务依赖续接失败：dependency_id=%s", claimed.get("id"),
                )
                try:
                    gateway.rollback_admission(admission.context, reason="executor_submit_failed")
                except Exception:
                    logger.exception(
                        "父任务依赖失败状态写回失败：dependency_id=%s", claimed.get("id"),
                    )
    except Exception as exc:
        logger.exception("dependency_scheduler_unavailable：父任务依赖调度暂不可用，保留持久队列：error_type=%s", type(exc).__name__)
    return claimed_count


def _dependency_loop() -> None:
    while not _DEPENDENCY_STOP.is_set():
        claimed = _dependency_tick()
        if claimed:
            # Drain only a finite batch per pass. This prevents a large ready
            # backlog from starving the rest of the process.
            continue
        _DEPENDENCY_WAKE.wait(_DEPENDENCY_INTERVAL_SECONDS)
        _DEPENDENCY_WAKE.clear()


def start_dependency_dispatcher(
    *, interval_seconds: float = 0.5, batch_size: int = 32,
) -> bool:
    """Start one persistent ready-queue scanner for completion handoffs."""
    from core.operations import task_gateway as gateway

    from core.runtime.execution_access import component_start_allowed
    if not component_start_allowed():
        return False
    global _DEPENDENCY_THREAD, _DEPENDENCY_INTERVAL_SECONDS, _DEPENDENCY_BATCH_SIZE
    with _DEPENDENCY_LOCK:
        _DEPENDENCY_INTERVAL_SECONDS = max(0.05, min(30.0, float(interval_seconds)))
        _DEPENDENCY_BATCH_SIZE = max(1, min(500, int(batch_size)))
        if _DEPENDENCY_THREAD is not None and _DEPENDENCY_THREAD.is_alive():
            _DEPENDENCY_WAKE.set()
            return False
        _DEPENDENCY_STOP.clear()
        try:
            recovered = gateway._operation().recover_stale_task_dependencies()
            if recovered:
                logger.warning("已恢复 %s 个超时的父任务依赖 claim", recovered)
        except Exception:
            logger.exception("恢复父任务依赖 claim 失败；持久 ready 扫描仍会继续")
        _DEPENDENCY_WAKE.set()
        _DEPENDENCY_THREAD = threading.Thread(
            target=_dependency_loop,
            name="operation-dependency-dispatcher",
            daemon=True,
        )
        _DEPENDENCY_THREAD.start()
        return True


def stop_dependency_dispatcher(*, timeout: float = 2.0) -> bool:
    global _DEPENDENCY_THREAD
    with _DEPENDENCY_LOCK:
        thread = _DEPENDENCY_THREAD
        if thread is None:
            return True
        _DEPENDENCY_STOP.set()
        _DEPENDENCY_WAKE.set()
    thread.join(max(0.0, float(timeout)))
    with _DEPENDENCY_LOCK:
        if _DEPENDENCY_THREAD is thread and not thread.is_alive():
            _DEPENDENCY_THREAD = None
    return not thread.is_alive()


def dependency_dispatcher_status() -> dict[str, object]:
    with _DEPENDENCY_LOCK:
        thread = _DEPENDENCY_THREAD
        return {
            "started": thread is not None,
            "alive": bool(thread and thread.is_alive()),
            "name": thread.name if thread is not None else None,
            "claim_owner": "operation-dependency-dispatcher",
        }


def notify_dependency_ready(dependency: dict | None = None) -> None:
    """Wake the persistent scanner for a row already marked ``ready``."""
    _DEPENDENCY_WAKE.set()


def drain_ready_dependencies(*, limit: int = 100, initialized: bool = False) -> int:
    """Wake and count durable ready rows without claiming them.

    Startup and child completion share the same scanner. Keeping this method
    notification-only is important: a startup caller must not claim a row and
    then hand it to a callback that attempts a second ready->running CAS.
    """
    from core.operations import task_gateway as gateway

    rows = gateway._operation().list_ready_task_dependencies(
        limit=limit, initialize=not initialized,
    )
    _DEPENDENCY_WAKE.set()
    return len(rows)
