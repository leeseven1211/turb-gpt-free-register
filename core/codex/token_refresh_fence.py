"""Codex Token 刷新的账号识别与未知结果围栏。"""
from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from typing import Any

from core.codex.token_refresh_contracts import (
    REQUEST_PENDING,
    RESOURCE_FAMILY,
    TASK_TYPE,
    _RECONCILIATION_MARKERS,
)
from core.storage import codex as db
from core.storage.operations import runtime as operation_runtime_store

logger = logging.getLogger("core.codex_token_refresh_service")

_RECONCILIATION_QUERY_BATCH_SIZE = 500

def _row_account(row: Mapping[str, Any], email: str) -> tuple[dict[str, Any] | None, int]:
    account = db.get_account_by_email(email) if email else None
    account_id = int(account.get("id") or 0) if account else 0
    return account, account_id


def _registered_account_id(row: Mapping[str, Any]) -> int:
    """Resolve the local account id used by the durable lease/fence.

    ``codex_credentials.account_id`` is normally the provider's ChatGPT
    account identifier, not the PostgreSQL ``registered_accounts.id``.  A
    numeric value remains a compatibility shortcut for migrated rows, but a
    normal producer scan must resolve by email before it can query B's
    reconciliation fence.
    """
    raw_registered_id = row.get("registered_account_id")
    if str(raw_registered_id or "").strip().isdigit() and int(raw_registered_id) > 0:
        return int(raw_registered_id)
    email = str(row.get("email") or "").strip()
    if email:
        _account, account_id = _row_account(row, email)
        if account_id > 0:
            return account_id
    raw_provider_id = row.get("account_id")
    if str(raw_provider_id or "").strip().isdigit() and int(raw_provider_id) > 0:
        return int(raw_provider_id)
    return 0


def _has_reconciliation_marker(value: object) -> bool:
    lowered = str(value or "").strip().lower()
    return any(marker in lowered for marker in _RECONCILIATION_MARKERS)

def _reconcile_abandoned_refresh_markers(rows: list[Mapping[str, Any]], *, mark_unknown: Callable[[str, str], None]) -> int:
    """Fence a pre-dispatch marker left by a crashed worker.

    Recovery is intentionally one-way: a pending marker with no active run is
    promoted to request_unknown. A scheduler may not infer that the provider
    did not rotate the token and send the grant again.
    """
    reconciled = 0
    for row in rows:
        if str(row.get("oauth_refresh_error") or "").strip().lower() != REQUEST_PENDING:
            continue
        filename = str(row.get("filename") or "").strip()
        email = str(row.get("email") or "").strip()
        _account, account_id = _row_account(row, email)
        if not account_id:
            mark_unknown(filename, "worker restart left refresh request_pending without account reference")
            reconciled += 1
            continue
        try:
            active = operation_runtime_store.active_run_for_account(
                account_id,
                resource_family=RESOURCE_FAMILY,
            )
        except Exception:
            logger.exception("检查 Codex token refresh orphan run 失败：filename=%s", filename)
            continue
        if active:
            continue
        mark_unknown(filename, "worker restart left refresh request_pending without active durable run")
        reconciled += 1
    return reconciled

def _reconciliation_account_ids(rows: list[Mapping[str, Any]]) -> set[int] | None:
    """Read B's durable producer fence for the accounts in this scan.

    ``None`` means the fence could not be read.  The scheduler must fail
    closed in that case; submitting a new refresh without proving the last
    native run is clear would defeat the remote-write intent contract.
    """
    try:
        account_ids = {
            account_id
            for row in rows
            if (account_id := _registered_account_id(row)) > 0
        }
    except Exception:
        logger.exception("解析 Codex token refresh producer account fence 失败")
        return None
    if not account_ids:
        return set()
    list_fence = getattr(operation_runtime_store, "list_reconciliation_accounts", None)
    if not callable(list_fence):
        logger.error("Codex token refresh 缺少 durable reconciliation producer fence")
        return None
    fenced_ids: set[int] = set()
    candidates = sorted(account_ids)
    for offset in range(0, len(candidates), _RECONCILIATION_QUERY_BATCH_SIZE):
        candidate_batch = candidates[offset:offset + _RECONCILIATION_QUERY_BATCH_SIZE]
        try:
            fenced = list_fence(
                task_type=TASK_TYPE,
                account_ids=candidate_batch,
                source_systems=("native_operations",),
                # The candidate filter is authoritative; batching prevents a
                # global LIMIT from dropping later candidates while B's query
                # deduplicates multiple runs for one account.
                limit=5000,
            )
        except Exception:
            logger.exception(
                "读取 Codex token refresh durable producer fence 失败：batch_offset=%s",
                offset,
            )
            return None
        for item in fenced:
            if (
                isinstance(item, Mapping)
                and str(item.get("account_id") or "").strip().isdigit()
                and int(item.get("account_id") or 0) > 0
            ):
                fenced_ids.add(int(item["account_id"]))
    return fenced_ids
