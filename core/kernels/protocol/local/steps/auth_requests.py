"""认证 JSON 提交与密码验证；依赖由调用方显式注入。"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PostJsonDependencies:
    """Capabilities resolved by the domain at this invocation."""
    json: Any
    ProtocolV2AuthError: Any
    _mark_auth_submission: Any
    _request_diagnostics: Any
    _request_error: Any
    _response_status: Any

def _post_json(session, url: str, *, headers: dict, payload: dict, operation: str, _deps: PostJsonDependencies) -> dict:
    json = _deps.json
    ProtocolV2AuthError = _deps.ProtocolV2AuthError
    _mark_auth_submission = _deps._mark_auth_submission
    _request_diagnostics = _deps._request_diagnostics
    _request_error = _deps._request_error
    _response_status = _deps._response_status
    try:
        response = session.post(
            url,
            headers=headers,
            data=json.dumps(payload, separators=(",", ":")),
            allow_redirects=False,
        )
    except Exception as exc:
        error = _request_error(exc, operation=operation)
        error.diagnostics = _request_diagnostics(
            exc,
            operation=operation,
            response_observed=error.response_observed,
        )
        raise _mark_auth_submission(error) from exc

    status = _response_status(response)
    if status is None or status < 200 or status >= 300:
        exc = RuntimeError(f"{operation} status={status or 0}")
        exc.response = response
        error = _request_error(exc, operation=operation)
        error.diagnostics = _request_diagnostics(
            exc,
            operation=operation,
            response_observed=error.response_observed,
        )
        raise _mark_auth_submission(error) from exc
    try:
        data = response.json()
    except Exception as exc:
        raise _mark_auth_submission(ProtocolV2AuthError(
            f"{operation}_invalid_response",
            category="response",
            roxy_fallback_allowed=True,
            response_observed=True,
        )) from exc
    if not isinstance(data, dict):
        raise _mark_auth_submission(ProtocolV2AuthError(
            f"{operation}_invalid_response",
            category="response",
            roxy_fallback_allowed=True,
            response_observed=True,
        ))
    return data

@dataclass(frozen=True)
class PasswordVerifyDependencies:
    """Capabilities resolved by the domain at this invocation."""
    ProtocolV2AuthError: Any
    _PASSWORD_PATH: Any
    _post_json: Any
    _request_diagnostics: Any
    _response_status: Any
    build_sentinel_header: Any
    request_sentinel_token: Any

def _password_verify(session, password: str, *, _deps: PasswordVerifyDependencies) -> dict:
    """Verify one saved OpenAI password, at most once per refresh run."""
    ProtocolV2AuthError = _deps.ProtocolV2AuthError
    _PASSWORD_PATH = _deps._PASSWORD_PATH
    _post_json = _deps._post_json
    _request_diagnostics = _deps._request_diagnostics
    _response_status = _deps._response_status
    build_sentinel_header = _deps.build_sentinel_header
    request_sentinel_token = _deps.request_sentinel_token
    if not password:
        raise ProtocolV2AuthError(
            "password_missing",
            category="configuration",
            roxy_fallback_allowed=False,
        )
    try:
        sentinel = request_sentinel_token(session, "password_verify")
        sentinel_header, so_header = build_sentinel_header(session, sentinel, "password_verify")
    except Exception as exc:
        error = ProtocolV2AuthError(
            "password_sentinel_failed",
            category="network",
            retryable=True,
            roxy_fallback_allowed=True,
        )
        # Sentinel 失败时尚未派发密码 POST，明确证据允许上层安全转浏览器。
        error.mutation_submitted = False
        error.action_dispatched = False
        error.diagnostics = _request_diagnostics(
            exc, operation="password_sentinel", response_observed=_response_status(getattr(exc, "response", None)) is not None,
        )
        raise error from exc
    headers = session.get_auth_headers(referer=_PASSWORD_PATH)
    headers["openai-sentinel-token"] = sentinel_header
    if so_header:
        headers["openai-sentinel-so-token"] = so_header
    return _post_json(
        session,
        "https://auth.openai.com/api/accounts/password/verify",
        headers=headers,
        payload={"password": password},
        operation="password_verify",
    )
