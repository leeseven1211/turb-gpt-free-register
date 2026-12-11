"""任务中心的默认重跑、取消和终止入口。"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any


_ACTIVE_OPERATION_TASK_STATUSES = frozenset({
    "queued", "running", "cancelling", "settling", "stopping", "waiting",
})


def default_operation_retry(task: Mapping[str, Any]) -> dict[str, Any]:
    """通过 durable storage 边界重试一个已注册的任务。

    该入口不绑定具体服务：只要任务类型已经注册 handler，任务中心就能在同一逻辑
    任务下创建新的 Run。远端结果未知时保留旧 Run 的请求证据，但不再阻止操作员
    创建新的 Run。
    """
    from core.operations import task_gateway

    from core.bulk_operations.execution import retry_managed
    managed_retry = retry_managed(task)
    if managed_retry is not None:
        return managed_retry
    if operation_is_deactivated(task):
        return {
            "accepted": False,
            "busy": False,
            "deactivated": True,
            "error": "账号已废号，不能重跑",
        }
    if str(task.get("status") or "").strip().lower() in _ACTIVE_OPERATION_TASK_STATUSES:
        return {"accepted": False, "busy": True, "error": "任务仍在执行"}
    task_id = int(task.get("id") or 0)
    if not task_id:
        return {"accepted": False, "busy": False, "error": "任务缺少 id"}
    try:
        run = task_gateway._operation().retry_runtime_task(
            task_id,
            trigger="manual_retry",
            data={"retry_action": "manual_retry"},
        )
    except (LookupError, ValueError) as exc:
        if "账号已废号" in str(exc):
            return {
                "accepted": False,
                "busy": False,
                "deactivated": True,
                "error": "账号已废号，不能重跑",
            }
        return {
            "accepted": False,
            "busy": False,
            "reconcile_required": "核验" in str(exc),
            "error": str(exc),
        }
    task_gateway.notify_dispatch()
    return {
        "accepted": True,
        "busy": False,
        "reused": False,
        "task_id": task_id,
        "run_id": int(run.get("id") or 0) or None,
        "account_id": int(task.get("account_id") or 0) or None,
        "email": str(task.get("email_snapshot") or ""),
        "status": "queued",
        "source_system": str(task.get("source_system") or "native_operations"),
    }


def default_operation_cancel(task: Mapping[str, Any]) -> dict[str, Any]:
    """Request cooperative cancellation for a registered durable operation."""
    from core.operations import task_gateway

    active = next(
        (
            run for run in reversed(task.get("runs") or [])
            if isinstance(run, Mapping)
            and str(run.get("status") or "").strip().lower()
            in _ACTIVE_OPERATION_TASK_STATUSES
        ),
        None,
    )
    if not active:
        return {
            "ok": True,
            "running": False,
            "state": "empty",
            "message": "任务没有活跃 attempt",
        }
    run_id = int(active.get("id") or 0)
    if not run_id:
        return {"ok": False, "error": "活动 attempt 缺少 id"}
    try:
        expected_status = str(task.get("_expected_run_status") or "")
        if expected_status:
            run = task_gateway._operation().request_run_cancel(
                run_id,
                reason="用户手动停止统一 durable operation",
                expected_status=expected_status,
            )
        else:
            run = task_gateway._operation().request_run_cancel(
                run_id,
                reason="用户手动停止统一 durable operation",
            )
    except LookupError as exc:
        return {"ok": False, "error": str(exc)}
    if run.get("cancel_skipped"):
        return {
            "ok": False,
            "state": str(run.get("state") or run.get("status") or "unknown"),
            "message": run.get("message") or "任务状态已变化，请刷新后重试",
        }
    task_gateway.notify_dispatch()
    state = str(run.get("status") or "cancelling")
    return {
        "ok": True,
        "run_id": run_id,
        "running": state != "cancelled",
        "state": state,
        "message": "已记录停止请求，任务将在安全检查点收口",
    }


def default_operation_terminate(task: Mapping[str, Any]) -> dict[str, Any]:
    """强制收口一个已注册 durable operation；不尝试杀 worker 线程。"""
    from core.operations import task_gateway

    active = next(
        (
            run for run in reversed(task.get("runs") or [])
            if isinstance(run, Mapping)
            and str(run.get("status") or "").strip().lower()
            in _ACTIVE_OPERATION_TASK_STATUSES
        ),
        None,
    )
    if not active:
        return {
            "ok": True,
            "running": False,
            "state": "empty",
            "message": "任务没有活跃 attempt",
        }
    run_id = int(active.get("id") or 0)
    if not run_id:
        return {"ok": False, "error": "活动 attempt 缺少 id"}
    try:
        run = task_gateway._operation().terminate_run(
            run_id, reason="用户手动终止统一 durable operation",
        )
    except LookupError as exc:
        return {"ok": False, "error": str(exc)}
    task_gateway.notify_dispatch()
    state = str(run.get("status") or "stopped")
    return {
        "ok": True,
        "run_id": run_id,
        "running": state in _ACTIVE_OPERATION_TASK_STATUSES,
        "state": state,
        "message": (
            "任务已取消" if state == "cancelled"
            else "任务已终止，但远端结果待核验" if state == "attention_required"
            else "任务已终止"
        ),
    }


def operation_requires_reconciliation(task: Mapping[str, Any] | None) -> bool:
    """Return whether a task retains unconfirmed remote-result evidence.

    该信号用于展示与人工核验，不再阻止任务中心在同一逻辑任务下创建新的 Run。
    """
    if not isinstance(task, Mapping):
        return False
    if str(task.get("status") or "").strip().lower() == "attention_required":
        return True
    summary = task.get("result_summary")
    if isinstance(summary, Mapping) and (
        str(summary.get("outcome") or "").strip().lower() == "request_unknown"
        or bool(summary.get("reconcile_required"))
    ):
        return True
    for run in task.get("runs") or []:
        if not isinstance(run, Mapping):
            continue
        run_summary = run.get("result_summary")
        if isinstance(run_summary, Mapping) and (
            str(run_summary.get("outcome") or "").strip().lower() == "request_unknown"
            or bool(run_summary.get("reconcile_required"))
        ):
            return True
    actions = task.get("next_actions")
    return any(
        isinstance(item, Mapping)
        and str(item.get("action") or "").strip().lower() == "reconcile"
        for item in (actions if isinstance(actions, list) else [])
    )


def operation_is_deactivated(task: Mapping[str, Any] | None) -> bool:
    """判断任务是否已有明确的账号停用结果。"""
    if not isinstance(task, Mapping):
        return False
    status = str(task.get("status") or "").strip().lower()
    target_status = str(task.get("target_status") or "").strip().lower()
    if status == "deactivated" or target_status in {"deactivated", "account_deactivated"}:
        return True
    summary = task.get("result_summary")
    if not isinstance(summary, Mapping):
        return False
    return any(
        str(summary.get(key) or "").strip().lower() == "deactivated"
        for key in ("status", "requested_status")
    )


def list_reconciliation_accounts(**kwargs: Any) -> list[dict[str, Any]]:
    """Read the shared account fence used by producers before credential writes."""
    from core.operations import task_gateway

    return task_gateway._operation().list_reconciliation_accounts(**kwargs)
