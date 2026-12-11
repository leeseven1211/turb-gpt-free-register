"""兼容旧账号任务并提供持久任务的提交、执行与调度入口。"""
from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from core.operations.operation_actions import (
    default_operation_cancel,
    default_operation_retry,
    default_operation_terminate,
    list_reconciliation_accounts,
    operation_is_deactivated,
    operation_requires_reconciliation,
)
from core.operations.operation_config_snapshot import (
    _SAFE_PASSWORD_POLICY_KEYS,
    _config_key_is_sensitive,
    _stored_config_snapshot,
    _thaw,
    normalize_config_snapshot,
)
from core.operations.operation_context import (
    OperationHandlerContext,
)
from core.operations.operation_context_settlement import (
    OperationResourceCleanupPending,
)
from core.operations.operation_dependency_dispatcher import (
    _dependency_tick,
    _mark_dependency_ready,
    dependency_dispatcher_status,
    drain_ready_dependencies,
    notify_dependency_ready,
    register_task_dependency,
    set_dependency_ready_handler,
    start_dependency_dispatcher,
    stop_dependency_dispatcher,
)
from core.operations.operation_handler_execution import (
    _execute_operation_handler,
)
from core.operations.operation_lease import (
    OperationLease,
    OperationLeaseLost,
    OperationLeaseUnavailable,
    _current_settlement_execution,
    _domain_scope,
)
from core.operations.operation_progress import (
    OperationTaskReporter,
)
from core.operations.operation_registry import (
    _DISPATCH_CAPACITY_HANDLERS,
    _DISPATCH_HANDLERS,
    _DISPATCH_HANDLER_LOCK,
    _OPERATION_ACTIONS,
    _OPERATION_ACTION_SOURCES,
    _OPERATION_HANDLERS,
    _OPERATION_HANDLER_ALLOWLISTS,
    _run_handler_snapshot,
    operation_action,
    register_dispatch_handler,
    register_operation_actions,
    register_operation_handler,
    registered_dispatch_types,
    registered_operation_types,
    unregister_dispatch_handler,
    unregister_operation_handler,
)
from core.operations.operation_result import (
    OperationResult,
    _coerce_operation_result,
    _operation_handler_result_payload,
)
from core.operations.operation_run_admission import (
    _handoff_execution,
    _operation_admission_arguments,
    _participates,
    admit_operation_run,
    execute_admitted,
    observe_operation_run,
    observe_operation_runs,
    rollback_admission,
)
from core.operations.operation_run_dispatcher import (
    _dispatch_registered_group,
    _reconcile_recovered_projections,
    _recover_stale_runtime_runs_if_due,
    _run_dispatch_loop,
    dispatch_registered_once,
    dispatcher_status,
    notify_dispatch,
    release_dispatch,
    reserve_dispatch,
    start_dispatcher,
    stop_dispatcher,
)
from core.operations.operation_submission import (
    submit_durable_operation,
)
from core.operations.runtime import (
    OperationAccountDeactivated,
    OperationCancelled,
    operation_context,
)
from core.operations.settlement_contracts import (
    SETTLEMENT_CONTROL_ERRORS,
    OperationSettlementConflict,
    OperationSettlementFenced,
    OperationSettlementPending,
    seal_intent,
)


from core.operations.settlement_contracts import thaw as settlement_thaw


logger = logging.getLogger(__name__)


def _legacy():
    from core.storage.operations import legacy_task_store

    return legacy_task_store


def _operation():
    from core.storage.operations import store as operation

    return operation


def _executor():
    from core.operations.executor import executor

    return executor


def init() -> None:
    return _legacy().init()


def create_batch(**kwargs: Any) -> str:
    return _legacy().create_batch(**kwargs)


def create_task(**kwargs: Any) -> int:
    return _legacy().create_task(**kwargs)


def start_task(task_id: int | None, **kwargs: Any) -> None:
    return _legacy().start_task(task_id, **kwargs)


def append_event(task_id: int | None, **kwargs: Any) -> dict[str, str] | None:
    return _legacy().append_event(task_id, **kwargs)


def finish_task(task_id: int | None, **kwargs: Any) -> None:
    result = _legacy().finish_task(task_id, **kwargs)
    if task_id:
        _mark_dependency_ready(
            child_source_system="account_action_tasks",
            child_source_id=str(int(task_id)),
            child_status=str(kwargs.get("status") or "failed"),
            child_result=kwargs.get("result_summary") if isinstance(kwargs.get("result_summary"), dict) else {},
        )
    return result


def recover_interrupted(**kwargs: Any) -> int:
    """Recover compatibility tasks outside the row-level durable fences."""
    return _legacy().recover_interrupted(**kwargs)


def list_tasks(**kwargs: Any) -> dict:
    return _legacy().list_tasks(**kwargs)


def get_task(task_id: int) -> dict | None:
    return _legacy().get_task(task_id)


def register_bulk_mutation_handler(operation: str, handler: Callable[..., Any], **kwargs: Any) -> None:
    """惰性转发批量命令的业务 handler 注册与参数白名单。"""
    from core.operations.bulk_mutation_worker import register_bulk_mutation_handler as register

    return register(operation, handler, **kwargs)


def submit_bulk_mutation(*args: Any, **kwargs: Any) -> dict[str, Any]:
    """惰性转发幂等批量命令提交。"""
    from core.operations.bulk_mutation_worker import submit_bulk_mutation as submit

    return submit(*args, **kwargs)


def run_bulk_mutation(run_id: int) -> dict[str, Any]:
    """惰性转发批量命令 Run 的领取与执行。"""
    from core.operations.bulk_mutation_worker import run_bulk_mutation as run

    return run(run_id)


# Short aliases make the contract convenient for maintenance service agents
# while keeping the descriptive names above as the canonical documentation.
submit_operation = submit_durable_operation
register_durable_handler = register_operation_handler
OperationContext = OperationHandlerContext


__all__ = [
    "init", "create_batch", "create_task", "start_task", "append_event", "finish_task",
    "recover_interrupted", "list_tasks", "get_task", "register_task_dependency",
    "set_dependency_ready_handler", "notify_dependency_ready", "drain_ready_dependencies",
    "start_dependency_dispatcher", "stop_dependency_dispatcher", "dependency_dispatcher_status",
    "register_dispatch_handler", "unregister_dispatch_handler", "registered_dispatch_types",
    "reserve_dispatch", "release_dispatch", "dispatch_registered_once",
    "notify_dispatch", "normalize_config_snapshot", "OperationResult",
    "OperationLeaseUnavailable", "OperationLeaseLost", "OperationLease", "OperationResourceCleanupPending",
    "OperationSettlementPending", "OperationSettlementConflict", "OperationSettlementFenced",
    "SETTLEMENT_CONTROL_ERRORS",
    "OperationTaskReporter", "OperationHandlerContext", "OperationContext",
    "register_operation_handler", "unregister_operation_handler", "registered_operation_types",
    "register_operation_actions", "operation_action", "operation_requires_reconciliation", "operation_is_deactivated",
    "default_operation_retry", "default_operation_cancel", "default_operation_terminate",
    "list_reconciliation_accounts",
    "submit_durable_operation", "submit_operation", "register_durable_handler",
    "register_bulk_mutation_handler", "submit_bulk_mutation", "run_bulk_mutation",
    "start_dispatcher", "stop_dispatcher", "dispatcher_status",
]
