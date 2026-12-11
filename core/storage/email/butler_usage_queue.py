"""已固定的 Butler 使用证据、历史归档队列与发送租约。"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from core.storage import postgres as postgres_store, records as record_store

_LEASE_SECONDS = 120


def _table():
    return postgres_store.qualified(record_store.EMAIL_USAGE_REPORTS.name)


def _address(value):
    return str(value or "").strip().lower()


def lock_address(cursor, address):
    cursor.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", ("email-usage:" + address,))


def has_success(email, *, cursor=None):
    if cursor is None:
        with record_store.transaction() as conn, conn.cursor() as current:
            return has_success(email, cursor=current)
    # 先等正在写入的成功结果提交，再允许后来调用方记录失败。
    lock_address(cursor, _address(email))
    cursor.execute(f"SELECT 1 FROM {_table()} WHERE address_norm = %s AND result = 'ok' LIMIT 1", (_address(email),))
    return bool(cursor.fetchone())


def read_allocation(address, *, conn):
    rows = record_store.list_rows(record_store.EMAIL_ADDRESS_ALLOCATIONS,
        where="LOWER(address) = %s", params=(address,), limit=1, conn=conn)
    return rows[0] if rows else None


def read_profile(profile_id, *, conn):
    return record_store.get_row(record_store.EMAIL_INBOX_PROFILES, int(profile_id), conn=conn)


def read_profile_by_key(inbox_key, *, conn):
    rows = record_store.list_rows(record_store.EMAIL_INBOX_PROFILES,
        where="inbox_key = %s", params=(inbox_key,), order_by="revision DESC", limit=1, conn=conn)
    return rows[0] if rows else None


def read_legacy_hme_intent(address, *, conn):
    rows = record_store.list_rows(record_store.EMAIL_BUTLER_CLAIM_INTENTS,
        where="address_norm = %s AND status = 'claimed'", params=(address,), order_by="id DESC", limit=1, conn=conn)
    return rows[0] if rows else None


def persist_evidence(event, *, cursor):
    if event["result"] == "ok":
        cursor.execute(f"UPDATE {_table()} SET state = 'superseded', updated_at = %s "
            "WHERE address_norm = %s AND result <> 'ok' AND state IN ('pending', 'blocked', 'local_only')",
            (record_store._now(), event["address_norm"]))
    rows = record_store.list_rows(record_store.EMAIL_USAGE_REPORTS, where="event_key = %s", params=(event["event_key"],), conn=cursor.connection)
    if rows:
        return rows[0]
    event_id = record_store.insert_row(record_store.EMAIL_USAGE_REPORTS, event, conn=cursor.connection)
    return record_store.get_row(record_store.EMAIL_USAGE_REPORTS, event_id, conn=cursor.connection)


def lock_legacy_allocation(address, source, *, cursor):
    cursor.execute(f"SELECT * FROM {postgres_store.qualified(record_store.EMAIL_ADDRESS_ALLOCATIONS.name)} "
        "WHERE LOWER(address) = %s AND source = %s ORDER BY id LIMIT 1 FOR UPDATE", (address, source))
    return record_store.merge_row(record_store.EMAIL_ADDRESS_ALLOCATIONS, cursor.fetchone())


def patch_legacy_allocation(row_id, changes, *, conn):
    record_store.patch_row(record_store.EMAIL_ADDRESS_ALLOCATIONS, row_id, changes, conn=conn)


def claim_next():
    with record_store.transaction() as conn, conn.cursor() as cur:
        # 与入队一致，先锁地址再锁事件行，sending 租约可跨提交。
        cur.execute(f"SELECT id, address_norm FROM {_table()} WHERE "
            "state IN ('pending', 'blocked') "
            "OR (state = 'sending' AND lease_until <= NOW()) ORDER BY id LIMIT 50")
        candidates = list(cur.fetchall())
        for candidate in candidates:
            address = candidate["address_norm"]
            cur.execute("SELECT pg_try_advisory_xact_lock(hashtextextended(%s, 0)) AS locked", ("email-usage:" + address,))
            if not cur.fetchone()["locked"]:
                continue
            cur.execute(f"SELECT * FROM {_table()} WHERE id = %s AND "
                "(state IN ('pending', 'blocked') "
                "OR (state = 'sending' AND lease_until <= NOW())) FOR UPDATE SKIP LOCKED", (candidate["id"],))
            row = record_store.merge_row(record_store.EMAIL_USAGE_REPORTS, cur.fetchone())
            if not row:
                continue
            if row["result"] != "ok" and has_success(address, cursor=cur):
                record_store.patch_row(record_store.EMAIL_USAGE_REPORTS, row["id"], {"state": "superseded"}, conn=conn)
                continue
            cur.execute(f"SELECT 1 FROM {_table()} WHERE address_norm = %s AND id <> %s "
                "AND state = 'sending' AND lease_until > NOW() LIMIT 1", (address, row["id"]))
            if cur.fetchone():
                continue
            changes = {"state": "sending", "lease_owner": uuid.uuid4().hex,
                "lease_until": datetime.now(timezone.utc) + timedelta(seconds=_LEASE_SECONDS), "attempts": row["attempts"] + 1}
            record_store.patch_row(record_store.EMAIL_USAGE_REPORTS, row["id"], changes, conn=conn)
            return {**row, **changes}
    return None


def finish_event(event, *, delivered=False, blocked=False, local_only=False, error=None):
    with record_store.transaction() as conn, conn.cursor() as cur:
        lock_address(cur, event["address_norm"])
        cur.execute(f"SELECT * FROM {_table()} WHERE id = %s AND state = 'sending' AND lease_owner = %s FOR UPDATE",
            (event["id"], event["lease_owner"]))
        current = cur.fetchone()
        if not current:
            return
        state = "local_only" if local_only else "delivered" if delivered else "blocked" if blocked else "pending"
        if event["result"] != "ok" and has_success(event["address_norm"], cursor=cur):
            state = "superseded"
        delay = min(3600, 5 * (2 ** min(int(event["attempts"]), 10)))
        record_store.patch_row(record_store.EMAIL_USAGE_REPORTS, event["id"], {
            "state": state, "lease_owner": None, "lease_until": None,
            "next_attempt_at": datetime.now(timezone.utc) + timedelta(seconds=delay) if state == "pending" else None,
            "delivered_at": datetime.now(timezone.utc) if delivered else None, "last_error": error,
            **({"delivery_reason": "usage_report_unsupported"} if local_only else {}),
        }, conn=conn)


def state_counts():
    counts = {state: 0 for state in ("pending", "sending", "delivered", "blocked", "superseded", "local_only")}
    with record_store.transaction() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT state, count(*) AS n FROM {_table()} GROUP BY state")
        for row in cur.fetchall():
            if row["state"] in counts:
                counts[row["state"]] = int(row["n"])
    return counts
