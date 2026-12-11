"""WebUI 历史调用方的账号执行入口，业务由核心层持有。"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from core.accounts import (
    completion_dependencies,
    completion_execution,
    operation_handlers,
    operation_results,
    operation_settings,
    setup_execution,
)
from core.operations import action_service, reconciliation, task_gateway


def _runtime_config_snapshot() -> Any | None:
    """兼容旧入口，配置快照由账号核心模块提供。"""
    return operation_settings.runtime_config_snapshot()


def _legacy_runtime_snapshot(settings: Mapping[str, Any]) -> dict[str, Any]:
    """兼容旧入口，沿用账号核心模块的旧格式快照。"""
    return operation_settings.legacy_runtime_snapshot(settings)


def _completion_settings_from_snapshot(
    snapshot: Mapping[str, Any] | None,
    *,
    fallback: Mapping[str, Any] | None = None,
) -> dict[str, object]:
    """兼容旧入口，由账号核心模块投影补全设置。"""
    return operation_settings.completion_settings_from_snapshot(snapshot, fallback=fallback)


def _runtime_submission_snapshot(settings: Mapping[str, Any]) -> tuple[Any, Mapping[str, str]]:
    """兼容旧入口，由账号核心模块捕获提交快照。"""
    return operation_settings.runtime_submission_snapshot(settings)


def _runtime_execution_settings(
    settings: Mapping[str, Any],
) -> tuple[Any, Mapping[str, str], dict[str, object]]:
    """兼容旧入口，保留配置捕获时机与本入口日志。"""
    from webui.runtime import logger

    return operation_settings.runtime_execution_settings(settings, operation_logger=logger)


def _account_setup_readback(
    account_id: int,
    email: str,
    steps: set[str],
    result: Mapping[str, Any],
) -> tuple[bool, dict[str, bool]]:
    """兼容旧入口，委托账号核心模块的唯一实现。"""
    return operation_results.account_setup_readback(
        account_id,
        email,
        steps,
        result,
    )


def _account_setup_receipt(
    account_id: int,
    email: str,
    steps: set[str],
    result: Mapping[str, Any],
) -> tuple[str, dict[str, Any]]:
    """兼容旧入口，委托账号核心模块的唯一实现。"""
    return operation_results.account_setup_receipt(
        account_id,
        email,
        steps,
        result,
    )


def _submit_native_account_setup_child(
    context: task_gateway.OperationHandlerContext,
    *,
    steps: set[str],
    task_trigger: str,
) -> dict[str, Any]:
    """兼容旧入口，委托账号核心模块的唯一实现。"""
    return setup_execution.submit_native_account_setup_child(
        context,
        steps=steps,
        task_trigger=task_trigger,
    )


def _safe_operation_result(
    value: Any,
    *,
    default_message: str = "账号操作未完成",
) -> task_gateway.OperationResult:
    """兼容旧入口，委托账号核心模块的唯一实现。"""
    return operation_results.safe_operation_result(
        value,
        default_message=default_message,
    )


_NativeTaskLifecycle = operation_results.NativeTaskLifecycle


def _run_account_completion_worker(
    email: str,
    *,
    account_id: int,
    task_id: int,
    task_trigger: str,
    planned_steps: list[str],
    settings: dict[str, object],
    initial_result_summary: dict[str, Any] | None = None,
    context: task_gateway.OperationHandlerContext | None = None,
    reservation_held: bool | None = None,
) -> task_gateway.OperationResult | None:
    """兼容旧入口，委托账号核心模块的唯一实现。"""
    return completion_execution.run_account_completion_worker(
        email,
        account_id=account_id,
        task_id=task_id,
        task_trigger=task_trigger,
        planned_steps=planned_steps,
        settings=settings,
        initial_result_summary=initial_result_summary,
        context=context,
        reservation_held=reservation_held,
    )


def _native_task_data(context: task_gateway.OperationHandlerContext) -> dict[str, Any]:
    """兼容旧入口，委托账号核心模块的唯一实现。"""
    return operation_results.native_task_data(
        context,
    )


def _finish_native_context(
    context: task_gateway.OperationHandlerContext,
    result: task_gateway.OperationResult,
) -> task_gateway.OperationResult:
    """兼容旧入口，委托账号核心模块的唯一实现。"""
    return operation_results.finish_native_context(
        context,
        result,
    )


def _handle_native_account_setup(context: task_gateway.OperationHandlerContext) -> task_gateway.OperationResult:
    """兼容旧入口，委托账号核心模块的唯一实现。"""
    return setup_execution.handle_native_account_setup(
        context,
    )


def _handle_native_account_completion(context: task_gateway.OperationHandlerContext) -> task_gateway.OperationResult:
    """兼容旧入口，委托账号核心模块的唯一实现。"""
    return completion_execution.handle_native_account_completion(
        context,
    )


def _handle_native_registration_resume(context: task_gateway.OperationHandlerContext) -> task_gateway.OperationResult:
    """兼容旧入口，历史注册续跑 handler 由账号核心模块持有。"""
    return operation_handlers.handle_native_registration_resume(context)


def _completion_deployment_unavailable(steps: set[str], settings: dict) -> dict | None:
    """兼容旧入口，补全能力组合由账号核心模块判断。"""
    return operation_settings.completion_deployment_unavailable(steps, settings)


def _retry_native_runtime_task(task: Mapping[str, Any]) -> dict[str, Any]:
    """兼容旧入口，任务重跑业务由动作应用层持有。"""
    return action_service.retry_runtime_task(task)


def _cancel_native_runtime_task(task: Mapping[str, Any]) -> dict[str, Any]:
    """兼容旧入口，任务停止业务由动作应用层持有。"""
    return action_service.cancel_runtime_task(task)


def _register_runtime_handlers() -> None:
    """组合根保留启动入口，注册状态仅由核心模块维护。"""
    operation_handlers.register_runtime_handlers()


def _legacy_recovery_exclusions(
    task_types: set[str] | frozenset[str] | tuple[str, ...],
    *,
    legacy_source_systems: tuple[str, ...] | list[str] | set[str] | frozenset[str] | None = None,
) -> dict[str, Any]:
    """兼容旧入口，行级恢复规则由核心 reconciliation 服务拥有。"""
    from webui.runtime import logger

    return reconciliation.legacy_recovery_exclusions(
        task_types, legacy_source_systems=legacy_source_systems, operation_logger=logger,
    )


def _legacy_recovery_allowed(task_types: set[str] | frozenset[str] | tuple[str, ...]) -> bool:
    """兼容旧入口，启动恢复使用核心服务的行级排除项。"""
    from webui.runtime import logger

    return reconciliation.legacy_recovery_allowed(task_types, operation_logger=logger)


def _handle_ready_completion_dependency(dependency: dict) -> None:
    """兼容旧入口，委托账号核心模块的唯一实现。"""
    return completion_dependencies.handle_ready_completion_dependency(
        dependency,
    )


def _submit_ready_completion_dependency(dependency: dict):
    """兼容旧入口，委托账号核心模块的唯一实现。"""
    return completion_dependencies.submit_ready_completion_dependency(
        dependency,
    )
