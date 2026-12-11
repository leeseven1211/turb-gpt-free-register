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
from core.operations.settlement_contracts import OperationSettlementConflict
from core.storage import codex as db
from core.storage.codex import refresh_markers
from core.storage.operations import runtime as operation_runtime_store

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
    from core.storage import postgres
    from psycopg.rows import dict_row

    marker_version = uuid.uuid4().hex
    with postgres.connect(row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            operation_runtime_store.fence_execution(
                cur, run_id, execution_id=execution_id, lease_token=lease_token,
            )
        row = refresh_markers.read_settlement_marker(conn, filename, for_update=True)
        content = (row or {}).get("content") or {}
        if not row or row.get("oauth_refresh_error") != _PENDING_MARKER or any(
            str(content.get(name) or "") != str(updated.get(name) or "")
            for name in ("access_token", "refresh_token")
        ):
            raise TokenRefreshRequestUnknownError(
                "refresh marker credential generation changed", credential_persisted=True,
            )
        if not refresh_markers.patch_settlement_marker(
            conn, row,
            {"oauth_refresh_settlement_run_id": int(run_id),
             "oauth_refresh_settlement_version": marker_version,
             "oauth_refresh_settlement_state": "pending"},
        ):
            raise TokenRefreshRequestUnknownError(
                "refresh marker generation changed", credential_persisted=True,
            )
        stamped = refresh_markers.read_settlement_marker(conn, filename)
        return {
            "filename": filename, "credential_id": int(row["id"]), "run_id": int(run_id),
            "marker_version": marker_version,
            "expected_record_version": str(stamped["__record_version"]),
            "expected_mtime": str(stamped.get("mtime") or ""),
        }


def apply_settlement_marker(payload: Mapping[str, Any], *, deadline: float | None = None) -> bool | dict:
    """按原凭证代际与行版本清除待结算标记。"""
    from core.storage import postgres
    from psycopg.rows import dict_row

    with postgres.connect(row_factory=dict_row, deadline=deadline) as conn:
        row = refresh_markers.read_settlement_marker(conn, str(payload["filename"]), for_update=True)
        if not row:
            return {"state": "superseded", "original_resource_disposition": "superseded"}
        if (
            int(row["id"]) != int(payload["credential_id"])
            or int(row.get("oauth_refresh_settlement_run_id") or 0) != int(payload["run_id"])
            or str(row.get("oauth_refresh_settlement_version") or "") != str(payload["marker_version"])
        ):
            return {"state": "superseded", "original_resource_disposition": "superseded"}
        if row.get("oauth_refresh_settlement_state") == "cleared" and row.get("oauth_refresh_error") is None:
            return True
        if (
            str(row["__record_version"]) != str(payload["expected_record_version"])
            or str(row.get("mtime") or "") != str(payload["expected_mtime"])
            or row.get("oauth_refresh_error") != _PENDING_MARKER
        ):
            raise OperationSettlementConflict("Codex original marker projection changed")
        return refresh_markers.patch_settlement_marker(
            conn, row,
            {"oauth_refresh_error": None, "oauth_refresh_settlement_state": "cleared"},
        )


def _mark_refresh_failure(filename: str, reason: str) -> None:
    if not filename:
        return
    try:
        db.mark_codex_oauth_refresh(filename, error=_safe_text(reason))
    except Exception:
        logger.exception("记录 Codex OAuth 刷新失败状态异常: filename=%s", filename)
