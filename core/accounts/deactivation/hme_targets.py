"""HME 扫描目标的规范化与持久化编码。"""
from __future__ import annotations

from core.accounts.deactivation import settings


def _normalise_hme_entries(entries) -> list[dict]:
    """Validate the alias snapshot carried by one durable bulk Run."""
    normalized: list[dict] = []
    seen: set[int] = set()
    for raw in entries or []:
        if not isinstance(raw, dict):
            continue
        try:
            account_id = int(raw.get("account_id") or 0)
        except (TypeError, ValueError):
            continue
        email = str(raw.get("email") or "").strip().lower()
        if account_id <= 0 or account_id in seen or "@" not in email:
            continue
        seen.add(account_id)
        normalized.append({"account_id": account_id, "email": email})
    return normalized


def _pack_hme_entries(entries) -> list[list[dict]]:
    """把 HME 目标编码成不会触发 operation 单层列表截断的持久化结构。"""
    normalized = _normalise_hme_entries(entries)
    return [
        normalized[index:index + settings._HME_PAYLOAD_CHUNK_SIZE]
        for index in range(0, len(normalized), settings._HME_PAYLOAD_CHUNK_SIZE)
    ]


def _hme_entries_from_run_data(data: dict | None) -> list[dict]:
    """读取新版分块结构，并兼容已经入库的旧版 ``accounts`` 列表。"""
    payload = data if isinstance(data, dict) else {}
    batches = payload.get("account_batches")
    flattened: list[dict] = []
    if isinstance(batches, list):
        for batch in batches:
            if isinstance(batch, list):
                flattened.extend(item for item in batch if isinstance(item, dict))
    if flattened:
        return _normalise_hme_entries(flattened)
    return _normalise_hme_entries(payload.get("accounts"))
