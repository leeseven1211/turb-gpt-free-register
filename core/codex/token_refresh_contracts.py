"""Codex Token 刷新的稳定错误类型、回执码值与脱敏规则。"""
from __future__ import annotations

import re

import requests


TASK_TYPE = "codex_token_refresh"
RESOURCE_FAMILY = "openai_interactive"
REQUEST_UNKNOWN = "request_unknown"
NEEDS_RECONCILIATION = "needs_reconciliation"
REQUEST_PENDING = "request_pending"
REAUTH_REQUIRED = "reauth_required"
_PENDING_MARKER = REQUEST_PENDING
_UNKNOWN_MARKER = f"{REQUEST_UNKNOWN}: {NEEDS_RECONCILIATION}"
_RECONCILIATION_MARKERS = (REQUEST_UNKNOWN, NEEDS_RECONCILIATION, REQUEST_PENDING)
_JWT_RE = re.compile(r"\beyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{8,}\b")
_CREDENTIAL_URL_RE = re.compile(r"(?i)(https?://)[^/@\s]+@")
_LONG_OPAQUE_RE = re.compile(r"\b[A-Za-z0-9_\-.]{48,}\b")


class TokenRefreshError(RuntimeError):
    """刷新流程的安全、可持久化错误基类。"""

    code = "token_refresh_failed"
    action_dispatched = False
    remote_response_received = False
    needs_reconciliation = False
    retryable = False

    def __init__(
        self,
        message: str,
        *,
        action_dispatched: bool = False,
        remote_response_received: bool = False,
        needs_reconciliation: bool = False,
        credential_persisted: bool = False,
        remote_request_id: str | None = None,
    ) -> None:
        super().__init__(str(message))
        self.action_dispatched = bool(action_dispatched)
        self.remote_response_received = bool(remote_response_received)
        self.needs_reconciliation = bool(needs_reconciliation)
        self.credential_persisted = bool(credential_persisted)
        self.remote_request_id = str(remote_request_id or "") or None


class TokenRefreshRequestUnknownError(TokenRefreshError):
    """远端可能已处理请求，但本地无法证明 refresh grant 结果。"""

    code = REQUEST_UNKNOWN
    needs_reconciliation = True

    def __init__(
        self,
        message: str,
        *,
        remote_response_received: bool = False,
        credential_persisted: bool = False,
        remote_request_id: str | None = None,
    ) -> None:
        super().__init__(
            message,
            action_dispatched=True,
            remote_response_received=remote_response_received,
            needs_reconciliation=True,
            credential_persisted=credential_persisted,
            remote_request_id=remote_request_id,
        )


class TokenRefreshReauthRequiredError(TokenRefreshError):
    """远端明确拒绝旧 refresh token，需要重新 OAuth。"""

    code = REAUTH_REQUIRED

    def __init__(
        self,
        message: str,
        *,
        action_dispatched: bool = True,
        remote_response_received: bool = True,
    ) -> None:
        super().__init__(
            message,
            action_dispatched=action_dispatched,
            remote_response_received=remote_response_received,
        )


class TokenRefreshRejectedError(TokenRefreshError):
    """远端返回明确拒绝，但不是可安全自动重发的结果。"""

    code = "refresh_rejected"

    def __init__(self, message: str) -> None:
        super().__init__(message, action_dispatched=True, remote_response_received=True)


class TokenRefreshCancelledError(TokenRefreshError):
    """远端请求尚未发出前收到持久取消请求。"""

    code = "cancelled"


RefreshRequestUnknown = TokenRefreshRequestUnknownError
RefreshReauthRequired = TokenRefreshReauthRequiredError


def _observed_refresh_error(error, code, *, operation=TASK_TYPE, cause=None, **facts):
    error.diagnostic_facts = {"code": code, "operation": operation, **facts}
    if cause is not None:
        error.diagnostic_exception_type = type(cause).__name__
        if isinstance(cause, requests.Timeout):
            error.diagnostic_transport_kind = "timeout"
        elif isinstance(cause, requests.ConnectionError):
            error.diagnostic_transport_kind = "connection"
    return error


def _safe_text(value: object, limit: int = 500) -> str:
    """保留错误码/类型，移除凭证、代理凭据和可能的长 opaque 值。"""
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    text = _CREDENTIAL_URL_RE.sub(r"\1<redacted>@", text)
    text = _JWT_RE.sub("<redacted-jwt>", text)
    text = _LONG_OPAQUE_RE.sub("<redacted>", text)
    return text[:limit]


def _safe_error(exc: BaseException) -> str:
    return _safe_text(f"{type(exc).__name__}: {exc}")


def _attach_remote_request_id(exc: BaseException, request_id: str) -> BaseException:
    try:
        setattr(exc, "remote_request_id", request_id)
    except Exception:
        pass
    return exc
