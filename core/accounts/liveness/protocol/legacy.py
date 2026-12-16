"""历史协议入口的兼容门面。v1 完整刷新已退役。"""
from __future__ import annotations

import logging
import threading
from datetime import datetime
from pathlib import Path
from typing import Callable

from core.auth.email_guard import serialize_email_auth
from core.auth.protocol.login_steps import (
    _clear_optional_bootstrap_circuit, _is_retryable_network_error,
    _complete_recent_login_on_session, perform_recent_login,
    _network_preflight_with_retry, _session_identity_payload,
    _validate_with_retry, _warm_authenticated_session,
    _warm_protocol_login_context,
)
from core.runtime.paths import task_log_root

logger = logging.getLogger("core.account_liveness")
_LOG_DIR = task_log_root()
_RUNNING: set[str] = set()
_RUNNING_LOCK = threading.Lock()


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def log_path(email: str) -> Path:
    safe = str(email or "").replace("/", "_").replace("\\", "_").replace(":", "_")
    return _LOG_DIR / f"live-check-{safe}.log"


def is_checking(email: str) -> bool:
    with _RUNNING_LOCK:
        return str(email or "").strip().lower() in _RUNNING


@serialize_email_auth
def check_account_liveness(
    email: str,
    proxy: str | None = None,
    *,
    clear_log: bool = True,
    proxy_supplier: Callable[[int], str | None] | None = None,
    on_remote_request_started=None,
    on_authenticated=None,
    on_network_failure=None,
    callback_handler=None,
) -> dict:
    """兼容旧 v1 调用；实际认证交给统一 protocol 刷新主线。"""
    del clear_log, callback_handler
    from core.accounts.liveness.protocol.refresh import refresh_access_token

    return refresh_access_token(
        email,
        proxy=proxy,
        proxy_supplier=proxy_supplier,
        on_remote_request_started=on_remote_request_started,
        on_authenticated=on_authenticated,
        on_network_failure=on_network_failure,
        allow_password_email_fallback=True,
    )


__all__ = [
    "_clear_optional_bootstrap_circuit", "_is_retryable_network_error",
    "_network_preflight_with_retry", "_session_identity_payload",
    "_validate_with_retry", "_warm_authenticated_session",
    "_warm_protocol_login_context", "_complete_recent_login_on_session",
    "check_account_liveness", "perform_recent_login", "log_path", "is_checking",
]
