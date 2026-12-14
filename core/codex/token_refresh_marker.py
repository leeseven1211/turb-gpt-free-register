"""Codex Token 刷新围栏与原凭证代际的结算标记。"""
from __future__ import annotations

import logging
import uuid
from collections.abc import Callable, Mapping
from typing import Any

from core.codex.token_refresh_contracts import (
    TokenRefreshRequestUnknownError,
    _PENDING_MARKER,
    _UNKNOWN_MARKER,
    _safe_error,
    _safe_text,
)
from core.storage import codex as db
from core.storage.codex import refresh_markers

logger = logging.getLogger("core.codex_token_refresh_service")


def _mark_unknown(filename: str, reason: str) -> None:
    marker = _safe_text(f"{_UNKNOWN_MARKER}: {_safe_error(RuntimeError(reason))}", 500)
    try:
        db.mark_codex_oauth_refresh(filename, error=marker)
    except Exception:
        logger.exception("记录 Codex token refresh request_unknown 失败：filename=%s", filename)


def _clear_refresh_marker_after_terminal(
    filename: str, *, mark_unknown: Callable[[str, str], None],
) -> bool:
    """兼容旧入口，在持久任务终态后清除生产者围栏。"""
    if not filename:
        return False
    try:
        db.mark_codex_oauth_refresh(filename, error=None)
    except Exception as exc:
        # The operation is already terminal. Leaving a pending/unknown marker
        # is safer than allowing a scheduler to infer that a refresh is safe.
        mark_unknown(filename, f"terminal refresh metadata writeback failed: {_safe_error(exc)}")
        logger.exception("清除 Codex token refresh terminal marker 失败：filename=%s", filename)
        return False
    return True


def _capture_settlement_marker(
    filename: str, run_id: int, updated: Mapping[str, Any], *,
    execution_id: str, lease_token: str,
) -> dict:
    """把读回核对后的凭证及行版本绑定到原 Run。"""
    try:
        return refresh_markers.capture_settlement_marker(
            filename, run_id, updated, execution_id=execution_id, lease_token=lease_token,
            marker_version=uuid.uuid4().hex, pending_marker=_PENDING_MARKER,
        )
    except refresh_markers.MarkerGenerationChanged as exc:
        raise TokenRefreshRequestUnknownError(str(exc), credential_persisted=True) from None


def apply_settlement_marker(payload: Mapping[str, Any], *, deadline: float | None = None) -> bool | dict:
    """按原凭证代际与行版本清除待结算标记。"""
    return refresh_markers.apply_settlement_marker(payload, pending_marker=_PENDING_MARKER, deadline=deadline)


def _mark_refresh_failure(filename: str, reason: str) -> None:
    if not filename:
        return
    try:
        db.mark_codex_oauth_refresh(filename, error=_safe_text(reason))
    except Exception:
        logger.exception("记录 Codex OAuth 刷新失败状态异常: filename=%s", filename)
