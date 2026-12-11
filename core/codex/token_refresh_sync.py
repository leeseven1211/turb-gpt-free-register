"""Codex 凭证刷新后的 Sub2API 同步。"""
from __future__ import annotations

import json
import logging
from functools import partial
from typing import Any

from config import codex as _cfg
from core.codex.token_refresh_contracts import _safe_error
from core.storage import codex as db

logger = logging.getLogger("core.codex_token_refresh_service")

def _sync_sub2_if_needed(filename: str, *, diagnostic_details: dict[str, Any] | None = None) -> dict[str, Any]:
    row = db.get_codex_account(filename) or {}
    if not bool(getattr(_cfg, "CODEX_TOKEN_AUTO_SYNC_SUB2API", True)):
        return {"status": "disabled"}
    account_deactivated = str(row.get("oauth_account_status") or "").strip().lower() == "deactivated"
    if not account_deactivated and str(row.get("email") or "").strip():
        linked_account = db.get_account_by_email(str(row.get("email") or "").strip())
        account_deactivated = db.account_is_deactivated(linked_account)
    if account_deactivated:
        return {
            "status": "blocked",
            "error_code": "account_deactivated",
            "error": "关联账号已停用，禁止自动同步 OAuth 凭证",
        }
    if int(row.get("sub2_uploaded_count") or 0) <= 0:
        return {"status": "not_previously_uploaded"}

    from core.integrations.sub2api import automatic_sync, client as sub2api_client, jobs

    text, _ = db.read_codex_credential(filename)
    stage = "read_credential"
    backend_identity = ""
    try:
        credential = json.loads(text)
        credential_id = jobs.sync_credential_id(filename, credential)
        backend_identity = sub2api_client.configured_backend_identity()
        upload_checkpoint = partial(automatic_sync.checkpoint, filename, credential_id, backend_identity)
        upload_checkpoint()
        stage = "upload"
        result = sub2api_client.upload_and_enable_configured_codex_oauth_credential(
            credential, checkpoint=upload_checkpoint, expected_backend=backend_identity,
        )
    except automatic_sync.AutomaticSyncRedirected as exc:
        return exc.result()
    except Exception as exc:
        if diagnostic_details is not None:
            diagnostic_details["exception"] = exc
        error = _safe_error(exc)
        db.mark_codex_sub2_sync_error(filename, error)
        summary = {
            "status": "failed", "error": error,
            "stage": getattr(exc, "stage", stage),
            "error_code": getattr(exc, "code", "sub2api_sync_execution_error"),
            "uploaded": bool(getattr(exc, "uploaded", False)),
            "sub2api_account_id": getattr(exc, "sub2api_account_id", None),
            "backend_identity": backend_identity or getattr(exc, "backend_identity", ""),
        }
        if stage == "upload":
            try:
                jobs.record_sync_failure(filename, summary)
            except Exception:
                logger.exception("Codex 刷新后的 sub2api 待补传状态保存失败")
                summary["retry_error_code"] = "sub2api_retry_persist_failed"
        return summary
    confirmed = jobs.record_sync_success(credential_id, credential, result)
    if not confirmed:
        return {
            "status": "failed", "stage": "persist_metadata",
            "error_code": "sub2api_local_confirmation_conflict",
            "error": "远端同步已完成，本地凭据或任务状态已变化，本次回执未写回",
            "uploaded": bool(result.get("uploaded")), "enabled": bool(result.get("enabled")),
            "sub2api_account_id": result.get("sub2api_account_id"),
            "local_confirmation": False,
        }
    return {"status": "success", "updated": result.get("updated"), "uploaded": True,
            "enabled": bool(result.get("enabled")), "sub2api_account_id": result.get("sub2api_account_id"),
            "local_confirmation": confirmed}
