"""改密请求的有限公共诊断与独立私有异常现场。"""
from __future__ import annotations

import json
import math
import os
import re
import traceback
import uuid
from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any

from core.runtime.paths import runtime_dir


_NATIVE_CATEGORIES = {
    "TlsError": "tls",
    "ConnectionError": "connection",
    "ProxyConnectionError": "proxy_connection",
    "ConnectionResetError": "connection_reset",
    "BodyError": "body",
    "BuilderError": "builder",
    "DecodingError": "decoding",
    "StatusError": "http_status",
    "RequestError": "request",
    "RedirectError": "redirect",
    "UpgradeError": "upgrade",
    "WebSocketError": "websocket",
    "TimeoutError": "timeout",
}
_BUILTIN_TYPES = {
    RuntimeError, ValueError, TypeError, OSError, ConnectionError,
    ConnectionResetError, ConnectionAbortedError, ConnectionRefusedError,
    TimeoutError, BrokenPipeError,
}
_INCOMPLETE_MESSAGE = re.compile(
    r"^is_request error: wreq::Error \{ kind: Request, uri: [^,\r\n]+, "
    r"source: Error \{ kind: SendRequest, source: Some\(netty::Error\(IncompleteMessage\)\)"
)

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


def _artifact_root():
    """诊断沿用独立运行目录，源码仓库的 logs/run 均被 Git 忽略。"""
    return runtime_dir() / "diagnostics" / "password-reset-request-errors"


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


def native_password_reset_failure_diagnostics(value: Any) -> dict | None:
    """将 native cooldown 细节映射到既有公共发码诊断契约。"""
    if not isinstance(value, Mapping):
        return None
    detail = value.get("detail")
    if not isinstance(detail, Mapping):
        return None
    cause = value.get("cause_code") or value.get("error_code")
    if not isinstance(cause, str):
        cause = None
    status = _safe_http_status(value.get("http_status"))
    if cause not in _COOLDOWN_REMOTE_CODES and status != 429:
        return None
    stage = value.get("stage")
    if not isinstance(stage, str):
        return None
    shape = _NATIVE_RESET_STAGE_SHAPES.get(stage)
    if shape is None:
        return None
    candidate = dict(detail)
    candidate.update(
        source=_NATIVE_RESET_SOURCE,
        stage=stage,
        endpoint=shape[0],
        operation=shape[1],
    )
    if status is not None:
        candidate["http_status"] = status
    if cause in _COOLDOWN_REMOTE_CODES:
        candidate["remote_error_code"] = cause
    return safe_password_reset_request_diagnostics(candidate)


def _known_types():
    """只认原生异常类身份，不根据同名类或任意异常文本认领来源。"""
    try:
        from wreq import exceptions
    except ImportError:
        return {}
    return {
        native: (name, _NATIVE_CATEGORIES[name])
        for name in _NATIVE_CATEGORIES
        if isinstance(native := getattr(exceptions, name, None), type)
    }


def _exception_fact(error, native_types):
    native = native_types.get(type(error))
    if native:
        return {
            "exception_type": native[0],
            "exception_module": type(error).__module__,
            "native_category": native[1],
        }
    if type(error) in _BUILTIN_TYPES:
        return {
            "exception_type": type(error).__name__,
            "exception_module": "builtins",
            "native_category": "not_observed",
        }
    return {
        "exception_type": "other",
        "exception_module": "other",
        "native_category": "not_observed",
    }


def _write_private_artifact(error, public):
    """以 0600 独占创建私有文件；公共结果不携带文件路径或异常原文。"""
    from core.operations.run_log import current_context

    context = current_context()
    task_id = context.get("task_id")
    run_id = context.get("run_id")
    task_id = task_id if type(task_id) is int and task_id > 0 else None
    run_id = run_id if type(run_id) is int and run_id > 0 else None
    root = _artifact_root()
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if root.is_symlink():
        raise OSError("private_diagnostic_directory_invalid")
    path = root / f"task-{task_id or 'unknown'}-run-{run_id or 'unknown'}-{uuid.uuid4().hex}.json"
    payload = {
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "task_id": task_id,
        "run_id": run_id,
        "method": public["method"],
        "endpoint": public["endpoint"],
        "exception_module": type(error).__module__,
        "exception_type": type(error).__name__,
        "exception_text": str(error),
        "traceback": "".join(traceback.format_exception(type(error), error, error.__traceback__)),
    }
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        json.dump(payload, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def capture_reset_request_error(error: BaseException, *, method: str, endpoint: str) -> dict:
    """观察本次异常，不改变控制类型、业务结果或请求次数。"""
    public = {
        "method": method if method == "POST" else "unknown",
        "endpoint": endpoint if endpoint == "password_reset_send_otp" else "unknown",
        "exception_type": "other",
        "exception_module": "other",
        "native_wreq_error": False,
        "native_category": "not_observed",
        "native_source": "not_observed",
        "causes": [],
        "cause_chain_truncated": False,
        "private_artifact_written": False,
    }
    try:
        native_types = _known_types()
        seen = set()
        current = error
        chain = []
        while isinstance(current, BaseException) and id(current) not in seen and len(chain) < 4:
            seen.add(id(current))
            chain.append(current)
            current = current.__cause__
        public["cause_chain_truncated"] = current is not None
        public.update(_exception_fact(error, native_types))
        public["causes"] = [_exception_fact(item, native_types) for item in chain[1:]]
        for item in chain:
            fact = _exception_fact(item, native_types)
            if fact["native_category"] == "not_observed":
                continue
            if not public["native_wreq_error"]:
                public["native_wreq_error"] = True
                public["native_category"] = fact["native_category"]
            if fact["native_category"] == "request" and _INCOMPLETE_MESSAGE.match(str(item)):
                public["native_source"] = "incomplete_message"
    except Exception:
        # 诊断提取失败不能替换调用方即将返回或抛出的原始业务异常。
        pass
    try:
        _write_private_artifact(error, public)
        public["private_artifact_written"] = True
    except Exception:
        # 磁盘、权限或格式异常均不得触发业务重试或泄露原始文本。
        pass
    return public
