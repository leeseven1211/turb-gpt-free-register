"""筛选到期凭证并受理周期刷新任务。"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from config import codex as _cfg
from core.codex.token_refresh_contracts import RESOURCE_FAMILY
from core.codex.token_refresh_fence import _has_reconciliation_marker
from core.storage import codex as db

def enqueue_due_credentials(
    *,
    reconcile_abandoned_refresh_markers: Callable[[list[Mapping[str, Any]]], int],
    reconciliation_account_ids: Callable[[list[Mapping[str, Any]]], set[int] | None],
    decorate_row: Callable[..., dict[str, Any]],
    registered_account_id: Callable[[Mapping[str, Any]], int],
    enqueue_refresh: Callable[..., dict[str, Any]],
) -> dict[str, int]:
    if not bool(getattr(_cfg, "CODEX_TOKEN_AUTO_REFRESH_ENABLED", True)):
        return {"started": 0, "skipped": 0, "reconciled": 0}
    maximum = max(1, min(200, int(getattr(_cfg, "CODEX_TOKEN_REFRESH_MAX_PER_CYCLE", 20) or 20)))
    started = 0
    skipped = 0
    rows = db.list_codex_accounts(archived="0")
    reconciled = reconcile_abandoned_refresh_markers(rows)
    reconciliation_accounts = reconciliation_account_ids(rows)
    for row in rows:
        decorated = decorate_row(row)
        if decorated.get("oauth_status") not in {"expiring", "expired"}:
            skipped += 1
            continue
        if not decorated.get("oauth_refreshable"):
            skipped += 1
            continue
        if decorated.get("oauth_reauth_required"):
            skipped += 1
            continue
        if _has_reconciliation_marker(
            decorated.get("oauth_refresh_error") or row.get("oauth_refresh_error")
        ):
            skipped += 1
            continue
        account_id = registered_account_id(row)
        if not account_id and str(row.get("email") or "").strip():
            # A named credential must resolve to the same registered account
            # used by enqueue_refresh before it can cross the remote-write
            # fence. Rows without even an email remain a compatibility path;
            # enqueue_refresh will reject them before submission.
            skipped += 1
            continue
        if account_id and (
            reconciliation_accounts is None or account_id in reconciliation_accounts
        ):
            skipped += 1
            continue
        if started >= maximum:
            skipped += 1
            continue
        queued = enqueue_refresh(str(row.get("filename") or ""), trigger="codex_token_refresh_scheduled")
        if queued.get("accepted"):
            started += 1
        else:
            skipped += 1
    return {"started": started, "skipped": skipped, "reconciled": reconciled}

def scheduler_enabled() -> bool:
    return bool(getattr(_cfg, "CODEX_TOKEN_AUTO_REFRESH_ENABLED", True))


def scheduler_interval_seconds() -> int:
    raw = int(getattr(_cfg, "CODEX_TOKEN_REFRESH_SCAN_INTERVAL_SECONDS", 86400) or 86400)
    return max(300, min(86400, raw))


def settings() -> dict[str, Any]:
    return {
        "enabled": bool(getattr(_cfg, "CODEX_TOKEN_AUTO_REFRESH_ENABLED", True)),
        "refresh_before_hours": int(getattr(_cfg, "CODEX_TOKEN_REFRESH_BEFORE_HOURS", 24) or 24),
        "scan_interval_seconds": int(getattr(_cfg, "CODEX_TOKEN_REFRESH_SCAN_INTERVAL_SECONDS", 86400) or 86400),
        "max_per_cycle": int(getattr(_cfg, "CODEX_TOKEN_REFRESH_MAX_PER_CYCLE", 20) or 20),
        "auto_sync_sub2api": bool(getattr(_cfg, "CODEX_TOKEN_AUTO_SYNC_SUB2API", True)),
        "durable_tasks": True,
        "scheduler_role": "producer_only",
        "dispatcher_role": "shared_task_gateway",
        "retry_policy": "no_automatic_refresh_retry",
        "request_unknown_next_action": "manual_reconcile",
        "resource_family": RESOURCE_FAMILY,
    }
