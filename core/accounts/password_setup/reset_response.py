"""解释协议密码重置的页面、发码诊断和 HTTP 响应。"""
from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit

from core.accounts.password_setup.reset_errors import _SAFE_CODE, _error
from core.codex.auth_page import _trusted_url


_COOLDOWN_DETAIL_KEYS = frozenset({
    "cooldownAction", "cooldown_action", "unlockAt", "unlock_at",
    "retryAfter", "retry_after", "cooldownUntil", "cooldown_until",
})
_RESET_RESPONSE_FIELDS = frozenset({
    "continue_url", "method", "page", "error", "errors", "code", "success",
    "oai-client-auth-session", "auth_session_mode", "email_verification_mode",
    "challenge", "challenge_id", "challengeId",
})
_RESET_PAGE_TYPES = frozenset({
    "email_otp_verification", "email_otp", "new_password", "password_reset",
    "reset_password", "login_password", "create_account_password", "about_you", "mfa_challenge",
})
_RESET_SESSION_MODES = _RESET_PAGE_TYPES | frozenset({
    "signup", "login", "passwordless_signup", "passwordless_login", "email_otp_send",
    "login_challenge", "existing_account", "existing_user",
})
_RESET_ERROR_CODES = frozenset({
    "invalid_auth_step", "invalid_state", "missing_session", "session_expired", "session_not_found",
    "sensitive_action_cooldown", "rate_limit_exceeded", "too_many_requests",
    "invalid_otp", "wrong_email_otp_code", "otp_expired", "access_denied",
})
_RESET_CONTINUE_PATHS = frozenset({
    "/email-verification", "/reset-password", "/reset-password/new-password",
    "/log-in/password", "/create-account/password", "/about-you",
})


def _selected_remote_error(payload: Any) -> tuple[str, dict | None]:
    candidates: list[tuple[Any, dict | None]] = []

    def visit(value: Any, *, depth: int = 0, owner: dict | None = None):
        if depth > 3:
            return
        if isinstance(value, dict):
            for key in ("error", "errors"):
                if key in value:
                    visit(value[key], depth=depth + 1, owner=value)
            for key in ("code", "error_code", "errorCode", "type"):
                if key in value:
                    candidates.append((value[key], value))
            if "details" in value:
                visit(value["details"], depth=depth + 1, owner=value)
        elif isinstance(value, list):
            for item in value[:8]:
                visit(item, depth=depth + 1, owner=owner)
        elif isinstance(value, str):
            candidates.append((value, owner))

    visit(payload)
    for value, owner in candidates:
        code = str(value or "").strip().lower()
        if _SAFE_CODE.fullmatch(code):
            return code, owner
    return "", None


def _safe_remote_code(payload: Any) -> str:
    return _selected_remote_error(payload)[0]


def reset_send_response_diagnostics(response: Any, headers: dict) -> dict:
    """只描述本次发码响应的固定字段、有限类别和存在性，不证明邮件投递。"""
    text = str(getattr(response, "text", "") or "")
    payload = {}
    body_kind = "empty"
    if text.strip():
        try:
            body = response.json()
        except Exception:
            body_kind = "not_json"
        else:
            body_kind = "json_object" if isinstance(body, dict) else "json_other"
            if isinstance(body, dict):
                payload = body
    status = getattr(response, "status_code", None)
    status = status if type(status) is int and 100 <= status <= 599 else None
    page = payload.get("page")
    page = page if isinstance(page, dict) else {}
    session = payload.get("oai-client-auth-session")
    session = session if isinstance(session, dict) else {}
    nested = page.get("payload")
    nested = nested if isinstance(nested, dict) else {}
    modes = []
    for source in (payload, page, nested, session):
        for key in ("mode", "auth_session_mode", "email_verification_mode", "screen_hint"):
            mode = source.get(key)
            if isinstance(mode, str) and mode in _RESET_SESSION_MODES and mode not in modes:
                modes.append(mode)
    page_type = page.get("type")
    remote_code = _safe_remote_code(payload)
    continuation = payload.get("continue_url")
    trusted = _trusted_url(continuation) if isinstance(continuation, str) and continuation else None
    outgoing = {str(key).lower(): bool(value) for key, value in headers.items()}
    return {
        "method": "POST", "endpoint": "password_reset_send_otp", "response_observed": True,
        "http_status": status, "body_kind": body_kind,
        "fields_present": sorted(set(payload) & _RESET_RESPONSE_FIELDS),
        "page_type": (
            page_type if isinstance(page_type, str) and page_type in _RESET_PAGE_TYPES
            else "other" if page_type else None
        ),
        "remote_error_code": remote_code if remote_code in _RESET_ERROR_CODES else "other" if remote_code else None,
        "session_modes": modes,
        "continue_path": (
            trusted.path if trusted and trusted.path in _RESET_CONTINUE_PATHS
            else "other" if continuation else None
        ),
        "auth_page_header_present": outgoing.get("openai-auth-page", False),
        "sentinel_header_present": outgoing.get("openai-sentinel-token", False),
        "server_session_present": bool(payload.get("oai-client-auth-session")),
        "server_challenge_present": any(
            bool(payload.get(key)) for key in ("challenge", "challenge_id", "challengeId")
        ),
    }


def check_reset_page_response(response: Any) -> None:
    """发码前要求实际返回可信的重置页，不用请求地址补造响应落点。"""
    url = getattr(response, "url", None)
    parsed = _trusted_url(url)
    absolute = urlsplit(url) if parsed is not None else None
    if (getattr(response, "status_code", None) == 200
            and absolute is not None and absolute.scheme == "https" and absolute.netloc
            and parsed.path == "/reset-password"):
        return
    raise _error(
        "password_reset_page_unconfirmed", "尚未确认进入可信的密码重置页面",
        stage="password_reset", category="auth", cause_code="reset_page_unconfirmed",
    )


def _response_payload(response: Any, *, allow_empty: bool) -> dict:
    text = str(getattr(response, "text", "") or "")
    try:
        payload = response.json()
    except Exception:
        if allow_empty and not text.strip():
            return {}
        raise ValueError("响应不是 JSON")
    if payload is None and allow_empty and not text.strip():
        return {}
    if not isinstance(payload, dict):
        raise ValueError("响应 JSON 不是对象")
    return payload


def _stage_is_otp(stage: str) -> bool:
    return str(stage or "").strip().lower() == "validate_otp"


def _stage_allows_empty_success(stage: str) -> bool:
    return str(stage or "").strip().lower() in {"send_otp", "reset"}


def _cooldown_detail(payload: Any) -> dict:
    detail: dict = {}
    _, selected = _selected_remote_error(payload)
    if selected is None and isinstance(payload, dict):
        selected = payload.get("error")
    # Root fields are fallback only; metadata follows the selected cause, never
    # unrelated error siblings or arbitrary nested response objects.
    for source in (payload, selected):
        if isinstance(source, dict):
            for key, item in source.items():
                if key in _COOLDOWN_DETAIL_KEYS and isinstance(item, (str, int, float, bool)):
                    detail[key] = item
    return detail


def check_reset_response(
    response: Any,
    *,
    stage: str,
    result_unknown: bool = False,
) -> dict:
    """校验一次改密请求响应并把远端错误归一化为稳定异常。"""
    status = getattr(response, "status_code", None)
    try:
        status = int(status)
    except (TypeError, ValueError):
        raise _error(
            "password_reset_response_invalid",
            "远端响应缺少有效 HTTP 状态",
            stage=stage,
            category="network",
            cause_code="http_status_missing",
            retryable=True,
            request_unknown=bool(result_unknown),
        ) from None

    if status == 200:
        try:
            payload = _response_payload(response, allow_empty=_stage_allows_empty_success(stage))
        except ValueError:
            raise _error(
                "password_reset_response_invalid",
                "远端响应格式无效",
                stage=stage,
                category="network",
                cause_code="response_not_json",
                retryable=False,
                request_unknown=bool(result_unknown),
                detail={"http_status": status},
            ) from None
    else:
        try:
            payload = _response_payload(response, allow_empty=True)
        except ValueError:
            payload = {}

    remote_code = _safe_remote_code(payload)
    explicit_failure = bool(payload.get("error")) or bool(payload.get("errors")) or payload.get("success") is False
    if status == 200 and not explicit_failure and remote_code != "sensitive_action_cooldown":
        return payload

    cause_code = remote_code or f"http_{status}"
    if status == 200 and not remote_code:
        cause_code = "remote_success_false" if payload.get("success") is False else "remote_error"
    detail = {"http_status": status}
    if remote_code:
        detail["remote_error_code"] = remote_code

    if status == 429 or remote_code == "sensitive_action_cooldown":
        detail.update(_cooldown_detail(payload))
        raise _error(
            "password_reset_cooldown" if remote_code == "sensitive_action_cooldown" else "password_reset_rate_limited",
            "改密请求被限流或冷却",
            stage=stage,
            category="network",
            cause_code=cause_code,
            retryable=True,
            request_unknown=bool(result_unknown) and status == 200,
            detail=detail,
        )

    if status in {401, 403}:
        raise _error(
            "password_reset_otp_rejected" if _stage_is_otp(stage) else "password_reset_rejected",
            "验证码被远端拒绝" if _stage_is_otp(stage) else "改密请求被远端拒绝",
            stage=stage,
            category="auth",
            cause_code=cause_code,
            detail=detail,
        )

    if status >= 500:
        raise _error(
            "password_reset_request_unknown" if result_unknown else "password_reset_network_failed",
            "改密结果待核验" if result_unknown else "远端改密服务暂时不可用",
            stage=stage,
            category="network",
            cause_code=cause_code,
            retryable=True,
            request_unknown=bool(result_unknown),
            detail=detail,
        )

    raise _error(
        "password_reset_otp_rejected" if _stage_is_otp(stage) else "password_reset_rejected",
        "验证码请求被远端拒绝" if _stage_is_otp(stage) else "改密请求被远端拒绝",
        stage=stage,
        category="auth",
        cause_code=cause_code,
        request_unknown=bool(result_unknown),
        detail=detail,
    )
