"""密码重设收尾的阶段结果、业务错误分类和安全错误投影。"""
from __future__ import annotations

import json
from typing import Any

from core.accounts.password_setup.reset_support import ProtocolPasswordResetError
from core.auth.state_machine import CancellationRequested
from core.operations.runtime import OperationCancelled
from core.operations.task_gateway import OperationLeaseLost

_SAFE_BUSINESS_CODES = {
    "account_deactivated",
    "account_not_found",
    "auth_failed",
    "forbidden",
    "invalid_token",
    "rate_limited",
    "security_policy",
    "token_expired",
    "token_revoked",
    "unauthorized",
}


def _error(code: str, *, stage: str, cause_code: str | None = None,
           category: str = "runtime", retryable: bool = False,
           request_unknown: bool = False) -> ProtocolPasswordResetError:
    cause = cause_code or code
    return ProtocolPasswordResetError(
        code, cause, stage=stage, category=category, cause_code=cause,
        retryable=retryable, request_unknown=request_unknown,
    )


def _code(error: BaseException, default: str) -> str:
    value = getattr(error, "cause_code", None) or getattr(error, "code", None)
    if isinstance(value, str) and value and len(value) <= 120 and all(
        char.isalnum() or char in {"_", "-", "."} for char in value
    ):
        return value
    return default


def _preview_code(value: Any) -> str:
    if isinstance(value, str):
        code = value.strip().lower()
        if code in _SAFE_BUSINESS_CODES:
            return code
        try:
            value = json.loads(value)
        except (TypeError, ValueError):
            return ""
    if isinstance(value, dict):
        for key in ("code", "error_code", "errorCode", "type"):
            code = str(value.get(key) or "").strip().lower()
            if code in _SAFE_BUSINESS_CODES:
                return code
        for key in ("error", "errors", "details"):
            code = _preview_code(value.get(key))
            if code:
                return code
    elif isinstance(value, list):
        for item in value[:8]:
            code = _preview_code(item)
            if code:
                return code
    return ""


def _business_cause(result: dict | None) -> str:
    if isinstance(result, dict):
        code = _preview_code(result.get("response_preview"))
        if code:
            return code
        for key in ("cause_code", "error_code", "code", "error"):
            code = _preview_code(result.get(key))
            if code:
                return code
        status = result.get("http_status")
        if isinstance(status, int):
            if status == 200:
                return "response_invalid"
            if status == 401:
                return "http_401"
            if status == 403:
                return "http_403"
            if status == 429:
                return "http_429"
            if status >= 500:
                return "http_5xx"
            return f"http_{status}"
    return "business_check_failed"


def _business_category(result: dict | None) -> str:
    if isinstance(result, dict):
        status = result.get("http_status")
        if status == 401:
            return "auth"
        if status == 403:
            return "security"
        if status == 200:
            return "response"
        if isinstance(status, int):
            return "network"
    return "network"


def _business_retryable(result: dict | None) -> bool:
    if not isinstance(result, dict):
        return True
    status = result.get("http_status")
    if isinstance(status, int):
        return status in {408, 409, 425, 429} or status >= 500
    return bool(result.get("retryable"))


def _result(*, stage: str, cause_code: str, retryable: bool = False,
            request_unknown: bool = False, error_category: str | None = None) -> dict[str, Any]:
    category = {
        "password_authentication": "auth",
        "credential_writeback": "runtime",
        "credential_readback": "runtime",
        "private_session_readback": "runtime",
        "business_verification": "network",
        "credential_completion": "runtime",
    }.get(stage, "runtime")
    message = {
        "password_authentication": "新密码认证会话验证失败",
        "credential_writeback": "新会话凭据保存失败",
        "credential_readback": "账号凭据读回核验失败",
        "private_session_readback": "私有协议会话读回核验失败",
        "business_verification": "新 AT 业务身份核验失败",
        "credential_completion": "改密收尾状态提交失败",
    }.get(stage, "密码重置收尾失败")
    return {
        "ok": False,
        "status": "failed",
        "error": "password_reset_completion_failed",
        "message": message,
        "error_category": error_category or category,
        "password_reset": "confirmed",
        "password_confirmed": True,
        "completion_pending": True,
        "stage": stage,
        "cause_code": cause_code,
        "retryable": bool(retryable),
        "request_unknown": bool(request_unknown),
    }


def _failure(error: BaseException, stage: str, default: str) -> dict:
    if isinstance(error, (CancellationRequested, OperationCancelled, OperationLeaseLost)):
        raise error
    if isinstance(error, ProtocolPasswordResetError):
        stage = getattr(error, "stage", None) or stage
    default = getattr(error, "cause_code", None) or getattr(error, "code", None) or default
    return _result(
        stage=stage,
        cause_code=default,
        retryable=bool(getattr(error, "retryable", False)),
        request_unknown=bool(getattr(error, "request_unknown", False)),
    )


def _success() -> dict[str, Any]:
    return {
        "ok": True,
        "status": "success",
        "message": "密码重置与新会话验证完成",
        "password_reset": "confirmed",
        "password_confirmed": True,
        "credentials_saved": True,
        "business_verified": True,
        "credential_writeback": "confirmed",
        "business_verification": "confirmed",
        "completion_pending": False,
    }


def _completed_recheck(result: dict[str, Any]) -> dict[str, Any]:
    result["completed_recheck"] = True
    result["completion_pending"] = False
    result["mutation_submitted"] = False
    result["action_dispatched"] = False
    return result
