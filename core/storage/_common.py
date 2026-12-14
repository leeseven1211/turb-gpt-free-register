# -*- coding: utf-8 -*-
"""仓储拆迁期间共享的进程锁、时间戳与行更新原语。"""
from __future__ import annotations

import threading
import weakref
from datetime import datetime, timezone

from core.storage import compat_export, postgres as postgres_store, records as record_store

_LOCK = threading.RLock()
# 注册任务进度是“读整行 JSONB → 改 → 写回”，同一个 job 的并发写必须串行。
# 不同 job 之间不应互相排队，因此按 job_id 分段；弱引用让锁随任务对象回收，
# 避免长进程累积几十万个锁。
_JOB_LOCKS: "weakref.WeakValueDictionary[int, threading.RLock]" = weakref.WeakValueDictionary()
_JOB_LOCKS_GUARD = threading.Lock()
_PLAN_CHECK_STALE_SECONDS = 120
_PLAN_CHECK_QUEUE_STALE_SECONDS = 1800

_POOL_SOURCE_SPECS = {
    "outlook": record_store.OUTLOOK_POOL,
    "generic_api": record_store.GENERIC_API_POOL,
    "cloudflare_domain": record_store.DOMAIN_POOL,
    "icloud_hide": record_store.ICLOUD_HIDE_POOL,
}


def job_lock(job_id: int) -> threading.RLock:
    """Return the per-job progress lock.

    The lock is only held for the read-modify-write of one job row; unrelated
    jobs can update progress concurrently instead of queueing on ``_LOCK``.
    """
    key = int(job_id)
    with _JOB_LOCKS_GUARD:
        lock = _JOB_LOCKS.get(key)
        if lock is None:
            lock = threading.RLock()
            _JOB_LOCKS[key] = lock
        return lock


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
    from sqlalchemy import func, select
    from core.storage.orm.domain_commands import all_rows, columns
    from core.storage.orm.record_entities import record_model

    model = record_model(spec)
    rows = all_rows(conn, select(*columns(model)).where(
        func.lower(model.email) == func.lower(str(email or "").strip())
    ).order_by(model.id).limit(1).with_for_update())
    return record_store.merge_row(spec, rows[0]) if rows else None
