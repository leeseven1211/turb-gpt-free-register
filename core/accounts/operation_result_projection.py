"""账号操作结果摘要与可公开诊断字段。"""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from core.accounts.liveness import service as live_check_service
from core.accounts.operation_receipts import (
    _password_reset_outcome, _replay_result_fields, _setup_step_result,
)
from core.accounts.password_setup.transport_diagnostics import safe_password_reset_request_diagnostics
from core.operations import task_gateway
from core.operations.diagnostics.adapters import account_setup as setup_diagnostics


def _safe_password_reset_request_diagnostics(value: Any) -> dict | None:
    return safe_password_reset_request_diagnostics(value)


def _safe_password_result_tree(value: Any) -> Any:
    """递归清洗改密步骤中的专用发码诊断，保留其他结果字段原样。"""
    if isinstance(value, Mapping):
        result = {}
        for key, item in value.items():
            if key in {"diagnostic", "step_diagnostics"}:
                continue
            if key == "cause_diagnostics":
                diagnostics = _safe_password_reset_request_diagnostics(item)
                if diagnostics is not None:
                    result[key] = diagnostics
            else:
                result[key] = _safe_password_result_tree(item)
        return result
    if isinstance(value, list):
        return [_safe_password_result_tree(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_safe_password_result_tree(item) for item in value)
    return value


def safe_operation_result(
    value: Any,
    *,
    default_message: str = "账号操作未完成",
) -> task_gateway.OperationResult:
    """保留具体失败原因，仅将无凭据的诊断字段写入任务摘要。"""
    if isinstance(value, task_gateway.OperationResult):
        return value
    result = dict(value) if isinstance(value, Mapping) else {}
    status = str(result.get("status") or "").strip().lower()
    message = str(result.get("message") or default_message)
    error = str(result.get("error") or "") or None
    diagnostic = setup_diagnostics.merge_step_diagnostics(result)
    summary = {
        key: result.get(key)
        for key in (
            "status", "ok", "message", "plan_check", "twofa_driver", "auth_source",
            "browser_opened", "account_status_persisted", "proxy_provider",
            "proxy_region", "proxy_mode", "credential_confirmed",
            "mutation_submitted", "action_dispatched", "reconcile_required", "manual_reconcile",
            "password_setup", "password_driver", "twofa_setup", "remote_receipt_state",
            "stop_requested", "step_results", "setup_step_results", "requested_steps",
            "password_reset", "password_confirmed", "credentials_saved", "business_verified",
            "credential_writeback", "business_verification", "completion_pending",
            "completed_recheck", "stage", "failure_stage",
            "replay_mode", "replay_status", "replay_driver", "replay_snapshot_id",
            "replay_evidence",
            "retryable",
            "email_invalid_marking",
        )
        if key in result and result.get(key) is not None
    }
    cause_code = str(result.get("cause_code") or result.get("error_code") or "")
    password_result = _password_reset_outcome(result)
    if password_result is None:
        candidate = _setup_step_result(result, "password")
        if isinstance(candidate, Mapping) and candidate is not result:
            password_result = candidate
    if password_result is not None:
        summary.update(_replay_result_fields(password_result))
        for key in (
            "password_reset", "password_confirmed", "credentials_saved",
            "business_verified", "completion_pending", "completed_recheck",
            "stage", "failure_stage", "cause_code", "retryable",
        ):
            if key not in summary and password_result.get(key) is not None:
                summary[key] = password_result.get(key)
        cause_code = str(
            cause_code
            or password_result.get("cause_code")
            or password_result.get("error_code")
            or password_result.get("error")
            or ""
        )
        error = error or str(
            password_result.get("cause_code")
            or password_result.get("error_code")
            or password_result.get("error")
            or ""
        ) or None
    if re.fullmatch(r"[a-z][a-z0-9_]{0,79}", cause_code):
        summary["cause_code"] = cause_code
    for key in ("auth_diagnostics", "cause_diagnostics"):
        diagnostics = (
            _safe_password_reset_request_diagnostics(result.get(key))
            if key == "cause_diagnostics"
            else live_check_service._safe_refresh_auth_diagnostics(result.get(key))
        )
        if not diagnostics and key == "cause_diagnostics":
            diagnostics = live_check_service._safe_refresh_auth_diagnostics(result.get(key))
        if not diagnostics and password_result is not None and key == "cause_diagnostics":
            diagnostics = _safe_password_reset_request_diagnostics(password_result.get(key))
            if not diagnostics:
                diagnostics = live_check_service._safe_refresh_auth_diagnostics(password_result.get(key))
        if diagnostics:
            summary[key] = diagnostics
    for key in ("password_setup", "step_results", "setup_step_results"):
        if key in summary:
            summary[key] = _safe_password_result_tree(summary[key])
    if password_result is not None and password_result.get("completion_pending") is True:
        return task_gateway.OperationResult(
            "failed",
            summary,
            message,
            error or cause_code or message,
            diagnostic=diagnostic,
        )
    if (
        status in {"unknown", "request_unknown", "pending_confirmation", "attention_required"}
        or summary.get("reconcile_required") is True or summary.get("manual_reconcile") is True
    ):
        return task_gateway.OperationResult.request_unknown(message, summary, error=error, diagnostic=diagnostic)
    if status in {"success", "completed"} or bool(result.get("ok")):
        return task_gateway.OperationResult.success(summary, message=message, diagnostic=diagnostic)
    if status in {"cancelled", "stopped"}:
        return task_gateway.OperationResult.cancelled(message, diagnostic=diagnostic)
    if status == "deactivated":
        return task_gateway.OperationResult("deactivated", summary, message, message, diagnostic=diagnostic)
    if status == "unsupported":
        return task_gateway.OperationResult("unsupported", summary, message, message, diagnostic=diagnostic)
    if status == "partial_success":
        return task_gateway.OperationResult("partial_success", summary, message, error or message, diagnostic=diagnostic)
    return task_gateway.OperationResult("failed", summary, message, error or message, diagnostic=diagnostic)
