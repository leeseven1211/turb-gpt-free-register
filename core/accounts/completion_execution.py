# -*- coding: utf-8 -*-
"""账号补全计划的执行编排与原生任务入口。"""
from __future__ import annotations

import logging
import sys
from collections.abc import Mapping
from typing import Any

from core import db, operation_task_store as operation_task_store
from core.accounts import completion_handoff, operation_results, operation_settings
from core.accounts import setup_execution as setup_execution
from core.accounts.completion_child_submission import submit_codex_child, submit_refresh_child, submit_setup_child
from core.accounts.completion_execution_state import CompletionExecutionState
from core.accounts.completion_handoff import register_child_dependency
from core.accounts.completion_inline_setup import execute_inline_setup
from core.accounts.email_invalid import (
    mark_invalid_email_result as mark_invalid_email_result,
    marking_diagnostic as marking_diagnostic,
)
from core.accounts.liveness import service as live_check_service
from core.accounts.operation_coordinator import RUNTIME_SOURCE_SYSTEM
from core.codex import operation_service as codex_operation_service
from core.codex import retry_service as codex_retry_service
from core.operations import task_gateway
from core.operations import task_gateway as account_task_store
from core.operations.diagnostics.adapters import account_setup as setup_diagnostics
from core.operations.diagnostics.adapters.aggregates import completion_observation

logger = logging.getLogger("webui.runtime")


_EXECUTION_ENTRY = sys.modules[__name__]


def apply_settlement_dependency(payload: Mapping[str, Any], *, deadline=None) -> bool:
    return completion_handoff.apply_settlement_dependency(_EXECUTION_ENTRY, payload, deadline=deadline)


def run_account_completion_worker(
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
    """Execute a config-driven completion plan and record one coordinator task."""
    from core.accounts.completion import STEP_LABELS, completion_plan

    state = CompletionExecutionState(
        _EXECUTION_ENTRY, email=email, account_id=account_id, task_id=task_id, task_trigger=task_trigger,
        planned_steps=planned_steps, settings=settings, initial_result_summary=initial_result_summary,
        context=context, reservation_held=reservation_held, step_labels=STEP_LABELS,
        completion_plan=completion_plan,
    )
    task_store = state.task_store
    result_summary = state.result_summary

    try:
        task_store.start_task(
            task_id,
            message=f"开始补全账号：{'、'.join(STEP_LABELS.get(step, step) for step in planned_steps)}",
        )
        task_store.append_event(
            task_id,
            stage="plan",
            message="已按当前配置生成账号补全计划",
            detail={"steps": list(planned_steps)},
            state="success",
        )
        remaining = set(planned_steps)

        if "refresh_at" in remaining:
            return submit_refresh_child(state, remaining)

        setup_steps = remaining & {"password", "plan_check", "twofa"}
        if setup_steps:
            if context is not None:
                return submit_setup_child(state, remaining, setup_steps)
            if execute_inline_setup(state, remaining, setup_steps):
                return None

        codex_handoff = submit_codex_child(state, remaining) if "codex" in remaining else None

        state.refresh_completion_state()
        task_status = "partial_success" if (
            result_summary.get("pending_steps") or result_summary.get("blocked") or result_summary.get("awaiting_steps")
        ) else "success"
        state.finish(
            task_id,
            status=task_status,
            message=(
                "补全步骤已完成，等待子任务成功后系统自动继续"
                if result_summary.get("awaiting_steps")
                else "已保存成功步骤，账号仍有未完成或受阻步骤，可重跑补齐"
                if task_status == "partial_success"
                else "补全计划已提交，独立操作将在任务中心继续执行"
            ),
            result_summary=result_summary,
            validation_method="account_completion_plan",
            **state.setup_observation,
        )
        if codex_handoff is not None:
            queued, codex_child_task_id, codex_dependency_payload = codex_handoff
            # 先写父任务的部分成功结果，再通知已完成的子任务触发续接。
            register_child_dependency(
                state,
                child_source_system=str(queued.get("source_system") or "native_operations"),
                child_source_id=queued.get("task_id") or codex_child_task_id or queued.get("source_id"),
                payload=codex_dependency_payload,
            )
        return context.last_result if context is not None else None
    except task_gateway.OperationLeaseUnavailable:
        raise
    except (
        task_gateway.OperationSettlementPending,
        task_gateway.OperationSettlementConflict,
        task_gateway.OperationSettlementFenced,
    ):
        raise
    except Exception as exc:
        state.boundary_exception = exc
        result_summary["error"] = f"{type(exc).__name__}: {str(exc)[:220]}"
        state.refresh_completion_state()
        state.finish(
            task_id,
            status="partial_success" if result_summary.get("completed_steps") else "failed",
            message="账号补全计划执行失败",
            error=result_summary["error"],
            result_summary=result_summary,
            validation_method="account_completion_plan",
            **state.setup_observation,
        )
        logger.exception("账号补全失败：email=%s", email)
        return context.last_result if context is not None else None
    finally:
        # 内联配置执行到这里才释放父租约；独立子任务分支在投递依赖前释放。
        state.release_parent_reservation()


def handle_native_account_completion(context: task_gateway.OperationHandlerContext) -> task_gateway.OperationResult:
    from core.accounts.completion import active_registration_job

    if active_registration_job(int(context.account_id or 0), context.email):
        raise task_gateway.OperationLeaseUnavailable(
            "该账号仍有注册任务正在执行，等待注册结束后补全账号"
        )
    data = operation_results.native_task_data(context)
    continuation = data.get("continuation_payload")
    continuation = dict(continuation) if isinstance(continuation, Mapping) else {}
    has_saved_plan = "remaining_steps" in continuation or "planned_steps" in data
    saved_steps = (
        continuation.get("remaining_steps")
        if "remaining_steps" in continuation
        else data.get("planned_steps")
    )
    planned_steps = [
        str(step or "").strip().lower()
        for step in saved_steps or []
        if str(step or "").strip()
    ]
    settings = operation_settings.completion_settings_from_snapshot(
        context.config_snapshot,
        fallback=continuation.get("settings") if isinstance(continuation.get("settings"), Mapping) else None,
    )
    # 空剩余计划表示子任务已全部消费，只有缺失计划字段的历史任务才重算。
    if not has_saved_plan:
        account = db.get_account(int(context.account_id or 0)) or {}
        from core.accounts.completion import completion_plan

        planned_steps = list(completion_plan(account, settings).get("missing_steps") or [])
    unavailable = operation_settings.completion_deployment_unavailable(set(planned_steps), settings)
    if unavailable:
        return operation_results.finish_native_context(context, task_gateway.OperationResult.failed(
            unavailable["error"], unavailable, diagnostic=completion_observation(
                {"required_steps": planned_steps}, status="failed",
                cause=unavailable.get("error_code") or "browser_unavailable_on_deployment")))
    initial_summary = continuation.get("result_summary")
    initial_summary = dict(initial_summary) if isinstance(initial_summary, Mapping) else {}
    for key in ("configured_steps", "required_steps", "blocked"):
        if key not in initial_summary and key in data:
            initial_summary[key] = data[key]
    if initial_summary is not None:
        # 已成功完成依赖的等待状态不应带入下一轮，保留各子任务的执行证据。
        for key in ("awaiting_steps", "deferred_steps", "continuation_steps", "completion_handoff"):
            initial_summary.pop(key, None)
    worker_kwargs = {
        "email": context.email,
        "account_id": int(context.account_id or 0),
        "task_id": context.task_id,
        "task_trigger": str(data.get("task_trigger") or context.run.get("trigger") or "manual_account_completion"),
        "planned_steps": planned_steps,
        "settings": settings,
        "initial_result_summary": initial_summary,
        "context": context,
        "reservation_held": False,
    }
    # 父任务只编排补全计划，账号交互租约由执行远端操作的独立子任务持有。
    run_account_completion_worker(**worker_kwargs)
    if context.last_result is not None:
        return context.last_result
    return operation_results.finish_native_context(
        context,
        task_gateway.OperationResult.failed("账号补全 handler 未报告终态"),
    )
