# -*- coding: utf-8 -*-
"""仓储拆迁期间共享的进程锁、时间戳与行更新原语。"""
from __future__ import annotations

import threading
from datetime import datetime, timezone

from core.storage import compat_export, postgres as postgres_store, records as record_store

_LOCK = threading.RLock()
_PLAN_CHECK_STALE_SECONDS = 120
_PLAN_CHECK_QUEUE_STALE_SECONDS = 1800

_POOL_SOURCE_SPECS = {
    "outlook": record_store.OUTLOOK_POOL,
    "generic_api": record_store.GENERIC_API_POOL,
    "cloudflare_domain": record_store.DOMAIN_POOL,
    "icloud_hide": record_store.ICLOUD_HIDE_POOL,
}


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _find_by_email(rows: list[dict], email: str) -> dict | None:
    target = (email or "").lower()
    return next((r for r in rows if (r.get("email") or "").lower() == target), None)


def _patch_row_and_export(spec, row_id: int, changes: dict, kind: str, *, conn=None) -> bool:
    """单行更新的快路径。

    走 _load_X/_save_X 那条接缝要读全表并逐行比对签名（243 个账号约 210 ms）；
    只改一行时没必要——直接发一条 UPDATE 即可（约 18 ms）。热路径用这个，
    需要整表语义的地方（批量导入、跨表事务）仍走接缝。
    """
    changed = record_store.patch_row(spec, int(row_id), changes, **({"conn": conn} if conn is not None else {}))
    if changed and kind not in {"accounts", "jobs", "outlook", "icloud_hide_emails"}:
        compat_export.schedule(kind)
    return changed


def _patch_account(acc_id: int, changes: dict, *, conn=None) -> bool:
    return _patch_row_and_export(record_store.ACCOUNTS, acc_id, changes, "accounts", conn=conn)


def _locked_row_by_email(conn, spec, email: str) -> dict | None:
    """在调用者事务中按不区分大小写的邮箱读取并锁定一行。"""
    table = postgres_store.qualified(spec.name)
    with conn.cursor() as cur:
        cur.execute(
            f'SELECT * FROM {table} WHERE lower("email") = lower(%s) '
            "ORDER BY id LIMIT 1 FOR UPDATE",
            (str(email or "").strip(),),
        )
        return record_store.merge_row(spec, cur.fetchone())
