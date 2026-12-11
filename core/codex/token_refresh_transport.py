"""单次 Codex Token 刷新请求及其响应分类。"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import requests

from config import codex as _cfg
from core.codex.token_refresh_contracts import (
    REAUTH_REQUIRED,
    REQUEST_UNKNOWN,
    TokenRefreshReauthRequiredError,
    TokenRefreshRejectedError,
    TokenRefreshRequestUnknownError,
    _observed_refresh_error,
    _safe_text,
)
from core.codex.token_refresh_metadata import refresh_error_requires_reauth


def _refresh_error(response: requests.Response) -> str:
    try:
        payload = response.json()
    except Exception:
        payload = {}
    if isinstance(payload, dict):
        raw_error = payload.get("error")
        nested_error = raw_error if isinstance(raw_error, dict) else {}
        code = str(
            nested_error.get("code")
            or payload.get("code")
            or (raw_error if isinstance(raw_error, str) else "")
        ).strip()
        description = str(
            nested_error.get("message")
            or payload.get("error_description")
            or payload.get("message")
            or ""
        ).strip()
        detail = ": ".join(part for part in (code, description) if part)
        if detail:
            return _safe_text(detail)
    return f"HTTP {int(getattr(response, 'status_code', 0) or 0)}"


def _request_refresh(refresh_token: str, *, config_snapshot: dict[str, Any] | None = None) -> dict[str, Any]:
    """只发送一次 refresh grant；网络不确定时绝不在本层自动重发。"""
    config_snapshot = config_snapshot or {}
    data = {
        "grant_type": "refresh_token",
        "client_id": str(config_snapshot.get("CODEX_CLIENT_ID") or getattr(_cfg, "CODEX_CLIENT_ID", "") or ""),
        "refresh_token": refresh_token,
    }
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json",
        "User-Agent": "turb-gpt-free-register/codex-token-refresh",
    }
    timeout = _request_timeout(config_snapshot)
    try:
        response = requests.post(
            str(config_snapshot.get("CODEX_TOKEN_URL") or getattr(_cfg, "CODEX_TOKEN_URL", "") or ""),
            headers=headers,
            data=data,
            timeout=timeout,
        )
    except requests.RequestException as exc:
        error = TokenRefreshRequestUnknownError(
            f"{REQUEST_UNKNOWN}: token endpoint {type(exc).__name__}",
            remote_response_received=False,
        )
        raise _observed_refresh_error(error, "codex_refresh_transport_error", cause=exc) from exc

    if response.status_code == 200:
        try:
            payload = response.json()
        except Exception as exc:
            error = TokenRefreshRequestUnknownError(
                f"{REQUEST_UNKNOWN}: token endpoint returned invalid JSON",
                remote_response_received=True,
            )
            raise _observed_refresh_error(
                error, "codex_refresh_response_invalid", http_status=response.status_code, cause=exc,
            ) from exc
        if not isinstance(payload, dict) or not str(payload.get("access_token") or "").strip():
            error = TokenRefreshRequestUnknownError(
                f"{REQUEST_UNKNOWN}: token endpoint response lacks access_token",
                remote_response_received=True,
            )
            raise _observed_refresh_error(error, "codex_refresh_response_invalid", http_status=response.status_code)
        return payload

    error = _refresh_error(response)
    if refresh_error_requires_reauth(error) or response.status_code in {400, 401}:
        rejected = TokenRefreshReauthRequiredError(f"{REAUTH_REQUIRED}: {_safe_text(error)}")
        raise _observed_refresh_error(rejected, REAUTH_REQUIRED, http_status=response.status_code)
    # A 408/429/5xx response is not proof that the remote side did not rotate
    # the credential. It is terminal-for-now, not an auto-retry.
    if response.status_code in {408, 409, 425, 429} or response.status_code >= 500:
        unknown = TokenRefreshRequestUnknownError(
            f"{REQUEST_UNKNOWN}: token endpoint HTTP {response.status_code}",
            remote_response_received=True,
        )
        observed_code = {
            429: "codex_refresh_http_rate_limited", 409: "codex_refresh_http_conflict",
        }.get(response.status_code, "codex_refresh_http_server_error" if response.status_code >= 500
              else "codex_refresh_http_unconfirmed")
        raise _observed_refresh_error(unknown, observed_code, http_status=response.status_code)
    rejected = TokenRefreshRejectedError(
        f"refresh token rejected: HTTP {response.status_code}: {_safe_text(error)}",
    )
    raise _observed_refresh_error(rejected, rejected.code, http_status=response.status_code)


def _config_value(snapshot: Mapping[str, Any] | None, *keys: str, default: Any = None) -> Any:
    values = snapshot if isinstance(snapshot, Mapping) else {}
    for key in keys:
        if key in values:
            return values[key]
    return default


def _request_timeout(snapshot: Mapping[str, Any] | None) -> int:
    raw = _config_value(
        snapshot,
        "request_timeout",
        "CODEX_REQUEST_TIMEOUT",
        default=getattr(_cfg, "CODEX_REQUEST_TIMEOUT", 30),
    )
    try:
        return max(5, min(300, int(raw or 30)))
    except (TypeError, ValueError):
        return 30
