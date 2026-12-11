"""改密请求的有限公共诊断与独立私有异常现场。"""
from __future__ import annotations

import json
import os
import re
import traceback
import uuid
from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any

from core.accounts.password_setup.public_transport_diagnostics import (
    _COOLDOWN_REMOTE_CODES,
    _NATIVE_RESET_SOURCE,
    _NATIVE_RESET_STAGE_SHAPES,
    _safe_http_status,
    safe_password_reset_request_diagnostics as safe_password_reset_request_diagnostics,
)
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


def _artifact_root():
    """诊断沿用独立运行目录，源码仓库的 logs/run 均被 Git 忽略。"""
    return runtime_dir() / "diagnostics" / "password-reset-request-errors"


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
