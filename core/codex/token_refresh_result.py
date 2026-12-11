"""Codex Token 刷新的终态回执与失败投影。"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from core.codex.token_refresh_contracts import REAUTH_REQUIRED, REQUEST_UNKNOWN, _safe_error, _safe_text
from core.operations import task_gateway

def _unknown_summary(
    filename: str,
    *,
    reason: str,
    action_dispatched: bool,
    remote_response_received: bool,
    credential_persisted: bool = False,
    remote_request_id: str | None = None,
) -> dict[str, Any]:
    summary = {
        "ok": False,
        "status": REQUEST_UNKNOWN,
        "error_code": REQUEST_UNKNOWN,
        "outcome": REQUEST_UNKNOWN,
        "reconcile_required": True,
        "needs_reconciliation": True,
        "next_action": "manual_reconcile",
        "retryable": False,
        "action_dispatched": bool(action_dispatched),
        "remote_response_received": bool(remote_response_received),
        "credential_persisted": bool(credential_persisted),
        "checkpoint": "refresh_request_dispatched" if action_dispatched else "preflight",
        "filename": filename,
        "error": _safe_text(reason),
    }
    if remote_request_id:
        summary["remote_request_id"] = _safe_text(remote_request_id, 80)
    return summary


def _failed_summary(
    filename: str,
    exc: BaseException,
    *,
    action_dispatched: bool,
    remote_response_received: bool,
    remote_request_id: str | None = None,
) -> dict[str, Any]:
    code = str(getattr(exc, "code", "token_refresh_failed") or "token_refresh_failed")
    next_action = "reauthorize" if code == REAUTH_REQUIRED else "manual_retry"
    summary = {
        "ok": False,
        "status": "failed",
        "error_code": code,
        "filename": filename,
        "error": _safe_error(exc),
        "next_action": next_action,
        "retryable": False,
        "action_dispatched": bool(action_dispatched),
        "remote_response_received": bool(remote_response_received),
        "checkpoint": "refresh_request_dispatched" if action_dispatched else "preflight",
    }
    if remote_request_id:
        summary["remote_request_id"] = _safe_text(remote_request_id, 80)
    return summary


def _cancelled_summary(filename: str, message: str) -> dict[str, Any]:
    return {
        "ok": False,
        "status": "cancelled",
        "error_code": "cancelled",
        "filename": filename,
        "message": _safe_text(message),
        "next_action": "none",
        "retryable": False,
        "action_dispatched": False,
        "remote_response_received": False,
        "checkpoint": "preflight",
    }


def _b_operation_result(
    status: str,
    *,
    message: str,
    summary: Mapping[str, Any],
    error: str | None = None,
    diagnostic: Mapping[str, Any] | None = None,
) -> Any:
    result_cls = getattr(task_gateway, "OperationResult", None)
    if result_cls is None:
        return {
            "status": status,
            "ok": status == "success",
            "message": _safe_text(message),
            "error": _safe_text(error) if error else None,
            "result_summary": dict(summary),
            **({"diagnostic": diagnostic} if diagnostic is not None else {}),
        }
    if status == REQUEST_UNKNOWN:
        return result_cls.request_unknown(_safe_text(message), dict(summary), diagnostic=diagnostic)
    if status == "success":
        return result_cls.success(dict(summary), message=_safe_text(message), diagnostic=diagnostic)
    if status == "cancelled":
        return result_cls.cancelled(_safe_text(message), diagnostic=diagnostic)
    return result_cls(
        status,
        dict(summary),
        _safe_text(message),
        _safe_text(error) if error else None,
        diagnostic=diagnostic,
    )

def deactivated_result(
    exc: BaseException, *, filename: str, remote_dispatched: bool, remote_response_received: bool,
    observe: Callable[..., Any],
) -> Any:
    summary = {
        "filename": filename,
        "status": "deactivated",
        "requested_status": "deactivated",
        "reason": "account_deactivated",
        "remote_request_started": bool(remote_dispatched),
        "remote_response_received": bool(remote_response_received),
    }
    return _b_operation_result(
        "deactivated",
        message="账号已确认停用，任务未继续执行",
        summary=summary,
        error=_safe_error(exc),
        diagnostic=observe(summary, exc),
    )

def cancelled_result(
    exc: BaseException, *, filename: str, email: str,
    observe: Callable[..., Any], update_account_state: Callable[..., None],
) -> Any:
    summary = _cancelled_summary(filename, str(exc))
    update_account_state(
        email,
        execution_status="empty",
        last_run_status="cancelled",
        error=_safe_error(exc),
        active_run_id=0,
    )
    return _b_operation_result(
        "cancelled",
        message="Codex token refresh 已在远端请求前取消",
        summary=summary,
        error=_safe_error(exc),
        diagnostic=observe(summary, exc),
    )

def unknown_result(
    exc: BaseException, *, filename: str, email: str, remote_dispatched: bool,
    remote_response_received: bool, credential_persisted: bool,
    observe: Callable[..., Any], mark_unknown: Callable[[str, str], None],
    update_account_state: Callable[..., None],
) -> Any:
    summary = _unknown_summary(
        filename,
        reason=_safe_error(exc),
        action_dispatched=remote_dispatched,
        remote_response_received=remote_response_received,
        credential_persisted=credential_persisted,
        remote_request_id=getattr(exc, "remote_request_id", None),
    )
    mark_unknown(filename, _safe_error(exc))
    update_account_state(
        email,
        execution_status="empty",
        last_run_status=REQUEST_UNKNOWN,
        error=_safe_error(exc),
        active_run_id=0,
    )
    return _b_operation_result(
        REQUEST_UNKNOWN,
        message="Codex refresh grant 结果待人工核验",
        summary=summary,
        error=_safe_error(exc),
        diagnostic=observe(summary, exc),
    )

def failed_result(
    exc: BaseException, *, filename: str, email: str, action_dispatched: bool,
    response_received: bool, observe: Callable[..., Any],
    mark_refresh_failure: Callable[[str, str], None], update_account_state: Callable[..., None],
) -> Any:
    summary = _failed_summary(
        filename,
        exc,
        action_dispatched=action_dispatched,
        remote_response_received=response_received,
        remote_request_id=getattr(exc, "remote_request_id", None),
    )
    mark_refresh_failure(filename, _safe_error(exc))
    update_account_state(
        email,
        execution_status="empty",
        last_run_status="failed",
        error=_safe_error(exc),
        active_run_id=0,
    )
    return _b_operation_result(
        "failed",
        message="Codex OAuth Token 刷新失败",
        summary=summary,
        error=_safe_error(exc),
        diagnostic=observe(summary, exc),
    )
