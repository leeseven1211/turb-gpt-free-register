"""持久任务的执行处理器、调度策略和动作注册表。"""
from __future__ import annotations

import threading
from collections.abc import Callable, Iterable, Mapping
from typing import TYPE_CHECKING, Any

from core.operations.operation_actions import (
    default_operation_cancel, default_operation_retry, default_operation_terminate,
)

if TYPE_CHECKING:
    from core.operations.operation_context import OperationHandlerContext


_DISPATCH_HANDLERS: dict[str, tuple[Callable[[int], Any], tuple[str, ...] | None]] = {}
_DISPATCH_CAPACITY_HANDLERS: dict[
    str,
    tuple[Callable[[Mapping[str, Any]], Any], Callable[[Any], Any]],
] = {}
_OPERATION_HANDLERS: dict[str, Callable[[OperationHandlerContext], Any]] = {}
_OPERATION_ACTIONS: dict[str, dict[str, Callable[[Mapping[str, Any]], Any]]] = {}
_OPERATION_ACTION_SOURCES: dict[str, tuple[str, ...] | None] = {}
_DISPATCH_HANDLER_LOCK = threading.RLock()

_OPERATION_HANDLER_ALLOWLISTS: dict[str, Iterable[str] | Mapping[str, str]] = {}


def registered_operation_types() -> tuple[str, ...]:
    with _DISPATCH_HANDLER_LOCK:
        return tuple(sorted(_OPERATION_HANDLERS))


def register_operation_handler(
    task_type: str,
    handler: Callable[[OperationHandlerContext], Any],
    *,
    source_systems: tuple[str, ...] | list[str] | None = ("native_operations",),
    config_allowlist: Iterable[str] | Mapping[str, str] | None = None,
    retry_handler: Callable[[Mapping[str, Any]], Any] | None = None,
    cancel_handler: Callable[[Mapping[str, Any]], Any] | None = None,
    terminate_handler: Callable[[Mapping[str, Any]], Any] | None = None,
    dispatch_capacity_key: Callable[[Mapping[str, Any]], Any] | None = None,
    dispatch_capacity_limit: Callable[[Any], Any] | None = None,
) -> None:
    """Register the reusable context-based durable handler contract.

    The handler is submitted to its task type's executor by the dispatcher.
    It receives a context only after the worker
    atomically claims the Run; it must perform business writeback and then
    return or call ``context.finish`` with an explicit result.
    """
    from core.operations import task_gateway

    name = str(task_type or "").strip()
    if not name:
        raise ValueError("task_type 不能为空")
    from core.operations.concurrency import resolve_admission_class

    resolve_admission_class(name)
    if not callable(handler):
        raise TypeError("operation handler 必须可调用")
    with _DISPATCH_HANDLER_LOCK:
        _OPERATION_HANDLERS[name] = handler
        if config_allowlist is not None:
            _OPERATION_HANDLER_ALLOWLISTS[name] = config_allowlist

    def invoke(run_id: int, *, _task_type: str = name) -> Any:
        return task_gateway._execute_operation_handler(_task_type, run_id)

    register_dispatch_handler(
        name,
        invoke,
        source_systems=source_systems,
        dispatch_capacity_key=dispatch_capacity_key,
        dispatch_capacity_limit=dispatch_capacity_limit,
    )
    # Maintenance adapters commonly only need to provide their execution
    # handler. Install the shared safe route actions at this boundary so a
    # newly migrated native type remains controllable from the task center.
    # Explicit adapter actions still replace these defaults one at a time.
    register_operation_actions(
        name,
        retry_handler=retry_handler or default_operation_retry,
        cancel_handler=cancel_handler or default_operation_cancel,
        terminate_handler=terminate_handler or default_operation_terminate,
        source_systems=source_systems,
    )


def unregister_operation_handler(task_type: str) -> None:
    name = str(task_type or "").strip()
    with _DISPATCH_HANDLER_LOCK:
        _OPERATION_HANDLERS.pop(name, None)
        _OPERATION_HANDLER_ALLOWLISTS.pop(name, None)
        _OPERATION_ACTIONS.pop(name, None)
        _OPERATION_ACTION_SOURCES.pop(name, None)
    unregister_dispatch_handler(name)


def register_operation_actions(
    task_type: str,
    *,
    retry_handler: Callable[[Mapping[str, Any]], Any] | None = None,
    cancel_handler: Callable[[Mapping[str, Any]], Any] | None = None,
    terminate_handler: Callable[[Mapping[str, Any]], Any] | None = None,
    source_systems: tuple[str, ...] | list[str] | None = ("native_operations",),
) -> None:
    """Register task-type route actions without coupling services to Flask.

    The route supplies the complete task read model.  A handler may return a
    normal response mapping or raise its own domain exception; the route owns
    HTTP status mapping.  Omitting one action preserves a previously installed
    action so adapters can register retry and cancel independently.
    """
    name = str(task_type or "").strip()
    if not name:
        raise ValueError("task_type 不能为空")
    if retry_handler is None and cancel_handler is None and terminate_handler is None:
        return
    with _DISPATCH_HANDLER_LOCK:
        actions = dict(_OPERATION_ACTIONS.get(name) or {})
        if retry_handler is not None:
            actions["retry"] = retry_handler
        if cancel_handler is not None:
            actions["cancel"] = cancel_handler
        if terminate_handler is not None:
            actions["terminate"] = terminate_handler
        _OPERATION_ACTIONS[name] = actions
        if source_systems is None:
            _OPERATION_ACTION_SOURCES[name] = None
        else:
            _OPERATION_ACTION_SOURCES[name] = tuple(
                str(item).strip() for item in source_systems if str(item).strip()
            )


def operation_action(
    task_type: str,
    action: str,
    *,
    source_system: str | None = None,
) -> Callable[[Mapping[str, Any]], Any] | None:
    with _DISPATCH_HANDLER_LOCK:
        name = str(task_type or "").strip()
        handler = (_OPERATION_ACTIONS.get(name) or {}).get(
            str(action or "").strip().lower()
        )
        if handler is None or source_system is None:
            return handler
        allowed_sources = _OPERATION_ACTION_SOURCES.get(name)
        if allowed_sources is not None and str(source_system).strip() not in allowed_sources:
            return None
        return handler


def register_dispatch_handler(
    task_type: str,
    handler: Callable[[int], Any],
    *,
    source_systems: tuple[str, ...] | list[str] | None = ("native_operations",),
    dispatch_capacity_key: Callable[[Mapping[str, Any]], Any] | None = None,
    dispatch_capacity_limit: Callable[[Any], Any] | None = None,
) -> None:
    """Register a durable run handler by task type and source namespace.

    Native handlers default to native rows so a compatibility task that still
    has its old service scheduler cannot be executed a second time. A handler
    that has completed a source migration can explicitly pass ``None`` or its
    allowed source systems.
    """
    name = str(task_type or "").strip()
    if not name:
        raise ValueError("task_type 不能为空")
    from core.operations.concurrency import resolve_admission_class

    resolve_admission_class(name)
    if not callable(handler):
        raise TypeError("task handler 必须可调用")
    if (dispatch_capacity_key is None) != (dispatch_capacity_limit is None):
        raise ValueError("dispatch capacity key 和 limit 必须同时提供")
    if dispatch_capacity_key is not None and not callable(dispatch_capacity_key):
        raise TypeError("dispatch capacity key 必须可调用")
    if dispatch_capacity_limit is not None and not callable(dispatch_capacity_limit):
        raise TypeError("dispatch capacity limit 必须可调用")
    allowed_sources = None if source_systems is None else tuple(
        str(item).strip() for item in source_systems if str(item).strip()
    )
    with _DISPATCH_HANDLER_LOCK:
        _DISPATCH_HANDLERS[name] = (handler, allowed_sources)
        if dispatch_capacity_key is None:
            _DISPATCH_CAPACITY_HANDLERS.pop(name, None)
        else:
            _DISPATCH_CAPACITY_HANDLERS[name] = (
                dispatch_capacity_key,
                dispatch_capacity_limit,
            )
    from core.operations.operation_run_dispatcher import notify_dispatch

    notify_dispatch()


def unregister_dispatch_handler(task_type: str) -> None:
    with _DISPATCH_HANDLER_LOCK:
        _DISPATCH_HANDLERS.pop(str(task_type or "").strip(), None)
        _DISPATCH_CAPACITY_HANDLERS.pop(str(task_type or "").strip(), None)
        _OPERATION_HANDLERS.pop(str(task_type or "").strip(), None)
        _OPERATION_HANDLER_ALLOWLISTS.pop(str(task_type or "").strip(), None)
        _OPERATION_ACTIONS.pop(str(task_type or "").strip(), None)
        _OPERATION_ACTION_SOURCES.pop(str(task_type or "").strip(), None)


def registered_dispatch_types() -> tuple[str, ...]:
    with _DISPATCH_HANDLER_LOCK:
        return tuple(sorted(_DISPATCH_HANDLERS))


def _run_handler_snapshot() -> tuple[
    dict[str, tuple[Callable[[int], Any], tuple[str, ...] | None]],
    dict[str, tuple[Callable[[Mapping[str, Any]], Any], Callable[[Any], Any]]],
]:
    with _DISPATCH_HANDLER_LOCK:
        return dict(_DISPATCH_HANDLERS), dict(_DISPATCH_CAPACITY_HANDLERS)
