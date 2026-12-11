"""密码重置请求的公共诊断字段白名单。"""
from __future__ import annotations

import math
from collections.abc import Mapping
from datetime import datetime
from typing import Any


_PASSWORD_RESET_ENDPOINT = "password_reset_send_otp"
_PASSWORD_RESET_OPERATION = "email_otp_send"
_NATIVE_RESET_STAGE_SHAPES = {
    "navigation": ("password_reset_page", "password_reset_navigation"),
    "send_otp": ("password_reset_send_otp", "email_otp_send"),
    "validate_otp": ("password_reset_validate_otp", "email_otp_validate"),
    "reset": ("password_reset", "password_reset"),
    "password_reset": ("password_reset", "password_reset"),
}
_NATIVE_RESET_SOURCE = "native_password_reset"
_PASSWORD_RESET_NATIVE_CATEGORIES = frozenset({
    "request", "tls", "connection", "proxy_connection", "connection_reset",
    "body", "builder", "decoding", "http_status", "redirect", "upgrade",
    "websocket", "timeout", "not_observed",
})
_PASSWORD_RESET_NATIVE_SOURCES = frozenset({"incomplete_message", "not_observed"})
_PASSWORD_RESET_EXCEPTION_TYPES = frozenset({
    "TlsError", "ConnectionError", "ProxyConnectionError", "ConnectionResetError",
    "BodyError", "BuilderError", "DecodingError", "StatusError", "RequestError",
    "RedirectError", "UpgradeError", "WebSocketError", "TimeoutError",
    "RuntimeError", "ValueError", "TypeError", "OSError", "BrokenPipeError",
    "ConnectionAbortedError", "ConnectionRefusedError", "other",
})
_PASSWORD_RESET_EXCEPTION_MODULES = frozenset({"exceptions", "builtins", "other"})
_COOLDOWN_DETAIL_KEYS = frozenset({
    "cooldownAction", "cooldown_action", "unlockAt", "unlock_at",
    "retryAfter", "retry_after", "cooldownUntil", "cooldown_until",
})
_COOLDOWN_ACTIONS = frozenset({"wait", "password_reset", "password_change"})
_COOLDOWN_REMOTE_CODES = frozenset({
    "sensitive_action_cooldown", "password_reset_cooldown",
    "password_reset_rate_limited", "rate_limit_exceeded",
    "too_many_requests", "rate_limited",
})


def _safe_http_status(value):
    return value if type(value) is int and 100 <= value <= 599 else None


def _safe_nonnegative_number(value):
    if isinstance(value, bool):
        return False
    if isinstance(value, (int, float)):
        try:
            return math.isfinite(float(value)) and value >= 0
        except (TypeError, ValueError, OverflowError):
            return False
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return False
        try:
            number = float(text)
        except (TypeError, ValueError, OverflowError):
            return False
        return math.isfinite(number) and number >= 0
    return False


def _safe_time_value(value):
    if _safe_nonnegative_number(value):
        return True
    if not isinstance(value, str):
        return False
    text = value.strip()
    if not text or len(text) > 80 or any(char in text for char in "\r\n\t"):
        return False
    try:
        datetime.fromisoformat(text.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return False
    return True


def _cooldown_details(value):
    found = {}

    def visit(item, depth=0):
        if depth > 3:
            return
        if isinstance(item, Mapping):
            for key, child in item.items():
                if key in _COOLDOWN_DETAIL_KEYS:
                    if key in {"cooldownAction", "cooldown_action"}:
                        if isinstance(child, str) and child in _COOLDOWN_ACTIONS:
                            found[key] = child
                    elif key in {"unlockAt", "unlock_at", "cooldownUntil", "cooldown_until"}:
                        if _safe_time_value(child):
                            found[key] = child
                    elif _safe_nonnegative_number(child):
                        found[key] = child
                elif isinstance(child, (Mapping, list, tuple)):
                    visit(child, depth + 1)
        elif isinstance(item, (list, tuple)):
            for child in list(item)[:8]:
                visit(child, depth + 1)

    visit(value)
    return found


def safe_password_reset_request_diagnostics(value: Any) -> dict | None:
    """保留发码及 native cooldown 的固定事实，不公开远端原文。"""
    if not isinstance(value, Mapping):
        return None
    endpoint = value.get("endpoint")
    operation = value.get("operation")
    native_stage = value.get("stage") if value.get("source") == _NATIVE_RESET_SOURCE else None
    if not isinstance(native_stage, str):
        native_stage = None
    native_shape = _NATIVE_RESET_STAGE_SHAPES.get(native_stage)
    known_shape = (endpoint, operation) == (_PASSWORD_RESET_ENDPOINT, _PASSWORD_RESET_OPERATION)
    known_shape = known_shape or (endpoint, operation) == native_shape
    status = _safe_http_status(value.get("http_status"))
    remote_code = value.get("remote_error_code")
    is_cooldown = (
        status == 429
        or isinstance(remote_code, str) and remote_code in _COOLDOWN_REMOTE_CODES
    )
    if not known_shape and not is_cooldown:
        return None
    result: dict[str, Any] = {}
    if known_shape:
        result.update(endpoint=endpoint, operation=operation)
    if value.get("source") == _NATIVE_RESET_SOURCE and native_shape:
        result["source"] = _NATIVE_RESET_SOURCE
        result["stage"] = native_stage
    if value.get("method") == "POST":
        result["method"] = "POST"
    for key in ("response_observed", "native_wreq_error", "private_artifact_written",
                "cause_chain_truncated"):
        if isinstance(value.get(key), bool):
            result[key] = value[key]
    native_category = value.get("native_category")
    if isinstance(native_category, str) and native_category in _PASSWORD_RESET_NATIVE_CATEGORIES:
        result["native_category"] = native_category
    native_source = value.get("native_source")
    if isinstance(native_source, str) and native_source in _PASSWORD_RESET_NATIVE_SOURCES:
        result["native_source"] = native_source
    for key, allowed in (
        ("exception_type", _PASSWORD_RESET_EXCEPTION_TYPES),
        ("exception_module", _PASSWORD_RESET_EXCEPTION_MODULES),
    ):
        item = value.get(key)
        if isinstance(item, str) and item in allowed:
            result[key] = item
    causes = value.get("causes")
    if isinstance(causes, (list, tuple)):
        safe_causes = []
        for item in list(causes)[:3]:
            if not isinstance(item, Mapping):
                continue
            cause = {}
            for key, allowed in (
                ("exception_type", _PASSWORD_RESET_EXCEPTION_TYPES),
                ("exception_module", _PASSWORD_RESET_EXCEPTION_MODULES),
            ):
                nested = item.get(key)
                if isinstance(nested, str) and nested in allowed:
                    cause[key] = nested
            nested_category = item.get("native_category")
            if (
                isinstance(nested_category, str)
                and nested_category in _PASSWORD_RESET_NATIVE_CATEGORIES
            ):
                cause["native_category"] = nested_category
            if cause:
                safe_causes.append(cause)
        if safe_causes:
            result["causes"] = safe_causes

    if is_cooldown:
        if status is not None:
            result["http_status"] = status
        if isinstance(remote_code, str) and remote_code in _COOLDOWN_REMOTE_CODES:
            result["remote_error_code"] = remote_code
        result.update(_cooldown_details(value))
    return result or None
