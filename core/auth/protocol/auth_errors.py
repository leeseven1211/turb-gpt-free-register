"""认证错误、提交回执与控制异常的共用分类。"""
from __future__ import annotations

import re
from core.auth.protocol.openai_auth import detect_account_unusable_response_body, detect_account_unusable_text
from core.network.response_diagnostics import auth_error_from_body, safe_response_headers

_PASSWORD_RESET_MARKERS = (
    "password_reset_required",
    "password_change_required",
    "reset_required",
)
_AUTH_MARKERS = (
    "invalid password",
    "incorrect password",
    "wrong password",
    "password is incorrect",
    "password_incorrect",
    "invalid_password",
    "wrong_password",
    "password_invalid",
    "password_rejected",
    "invalid_username_or_password",
    "invalid email or password",
    "incorrect email or password",
    "email or password is incorrect",
    "login failed",
    "密码错误",
    "邮箱或密码错误",
    "密码不正确",
)
_OTP_MARKERS = ("email-verification", "email_otp", "email otp", "one-time code", "验证码")
_MFA_MARKERS = ("mfa-challenge", "mfa_challenge", "totp", "multi-factor")



def _reraise_control(exception: BaseException) -> None:
    """保留经过兼容辅助函数包装的取消与执行租约失效信号。"""
    from core.auth.state_machine import CancellationRequested, StageTimeout
    from core.network.at_transport_recovery import AtRecoveryTimeout, current_scope
    from core.operations.runtime import OperationAccountDeactivated, OperationCancelled
    from core.operations.task_gateway import OperationLeaseLost
    from core.operations.task_gateway import SETTLEMENT_CONTROL_ERRORS

    pending, visited = [exception], set()
    while pending:
        current = pending.pop()
        if id(current) in visited:
            continue
        visited.add(id(current))
        if isinstance(current, (OperationCancelled, OperationLeaseLost, CancellationRequested,
                                OperationAccountDeactivated, *SETTLEMENT_CONTROL_ERRORS)):
            raise current
        if current_scope() is not None and isinstance(current, (AtRecoveryTimeout, StageTimeout)):
            raise current
        pending.extend(item for item in (current.__cause__, current.__context__) if item is not None)


class ProtocolAuthError(RuntimeError):
    """A classified failure that is safe to pass to the task layer."""

    def __init__(
        self,
        code: str,
        message: str | None = None,
        *,
        category: str = "auth",
        retryable: bool = False,
        roxy_fallback_allowed: bool = True,
        response_observed: bool = False,
    ):
        self.code = str(code)
        self.category = str(category)
        self.retryable = bool(retryable)
        # These outcomes are credential/verification decisions, not workflow
        # failures.  Never let a caller accidentally turn them into an
        # automatic browser retry that could submit the same credential again.
        self.roxy_fallback_allowed = bool(roxy_fallback_allowed) and self.code not in {
            "password_rejected",
            "password_result_unknown",
            "password_rejected_email_fallback_failed",
            "passwordless_fallback_unavailable",
            "mfa_rejected",
            "mfa_secret_missing",
        }
        self.response_observed = bool(response_observed)
        self.mutation_submitted: bool | None = None
        self.action_dispatched: bool | None = None
        self.reconcile_required = self.code == "password_result_unknown"
        self.diagnostics: dict = {}
        super().__init__(message or self.code)


def _response_status(response) -> int | None:
    try:
        status = int(getattr(response, "status_code", 0) or 0)
    except (TypeError, ValueError):
        return None
    return status or None


def _response_text(response) -> str:
    # This is used only for local classification.  It must never be returned or
    # logged because auth responses can contain challenge details.
    return str(getattr(response, "text", "") or "")


def _request_diagnostics(exc: BaseException, *, operation: str, response_observed: bool) -> dict:
    """Return only safe metadata for diagnosing an auth request failure."""
    response = getattr(exc, "response", None)
    status = _response_status(response)
    result = {
        "operation": str(operation),
        "failure_kind": "http_error" if response_observed else "transport_error",
        "exception_type": type(exc).__name__[:80],
        "http_status": status,
        "response_observed": bool(response_observed),
    }
    if response_observed and response is not None:
        auth_error = auth_error_from_body(_response_text(response))
        headers = safe_response_headers(getattr(response, "headers", None))
        if auth_error:
            result["auth_error"] = auth_error
        if headers:
            result["response_headers"] = headers
    # 提取数值型传输诊断码（兼容 wreq synthetic_curl_code），不透传含 Token/代理/URL 的原文。
    from core.network.wreq_transport import synthetic_curl_code

    curl_code = synthetic_curl_code(exc)
    if curl_code is None:
        match = re.search(r"curl:\s*\((28|35|56|60)\)", str(exc))
        curl_code = int(match.group(1)) if match else None
    if curl_code in {28, 35, 56, 60}:
        result["curl_error_code"] = int(curl_code)
    return result


def _mark_auth_submission(error: ProtocolAuthError) -> ProtocolAuthError:
    """认证 POST 已派发；保留原因，同时独立阻止不明回执的重复提交。"""
    error.mutation_submitted = True
    error.action_dispatched = True
    error.roxy_fallback_allowed = False
    error.reconcile_required = bool(
        not error.response_observed or error.code == "password_result_unknown"
        or error.code.endswith("_invalid_response")
        or error.code == "protocol_network_error"
    )
    if error.reconcile_required:
        error.roxy_fallback_allowed = False
        error.retryable = False
    return error


def _request_error(exc: BaseException, *, operation: str) -> ProtocolAuthError:
    response = getattr(exc, "response", None)
    status = _response_status(response)
    body = _response_text(response).lower()
    dead_code = detect_account_unusable_response_body(_response_text(response)) or detect_account_unusable_text(body)
    if dead_code:
        return ProtocolAuthError(
            "account_deactivated",
            category="account",
            roxy_fallback_allowed=False,
            response_observed=True,
        )

    if operation == "password_verify" and status in {400, 401, 403, 422}:
        if any(marker in body for marker in _PASSWORD_RESET_MARKERS):
            # 服务端明确要求重置/修改密码，不应被当作提交结果未知。
            return ProtocolAuthError(
                "password_change_required",
                category="auth",
                roxy_fallback_allowed=False,
                response_observed=True,
            )
        if any(marker in body for marker in _AUTH_MARKERS):
            return ProtocolAuthError(
                "password_rejected",
                category="auth",
                roxy_fallback_allowed=False,
                response_observed=True,
            )

    if operation == "mfa_verify" and status in {400, 401, 422}:
        return ProtocolAuthError(
            "mfa_rejected",
            category="auth",
            roxy_fallback_allowed=False,
            response_observed=True,
        )

    if status in {408, 425, 429} or (status is not None and status >= 500):
        code = "password_result_unknown" if operation == "password_verify" else "protocol_network_error"
        return ProtocolAuthError(
            code,
            category="network",
            retryable=True,
            roxy_fallback_allowed=operation != "password_verify",
            response_observed=True,
        )

    # A transport exception after the password POST is deliberately not treated
    # as a wrong password.  Re-submitting it could duplicate an auth action.
    if operation == "password_verify":
        return ProtocolAuthError(
            "password_result_unknown",
            category="network",
            retryable=False,
            roxy_fallback_allowed=False,
            response_observed=status is not None,
        )
    return ProtocolAuthError(
        f"{operation}_failed",
        category="auth",
        response_observed=status is not None,
    )

ProtocolV2AuthError = ProtocolAuthError
