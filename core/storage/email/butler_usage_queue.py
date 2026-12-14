"""已固定的 Butler 使用证据、历史归档队列与发送租约。"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from sqlalchemy import and_, func, or_, select, update
from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.session import orm_session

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
    model = record_model(record_store.EMAIL_USAGE_REPORTS)
    statement = select(model.id).where(model.address_norm == _address(email), model.result == 'ok').limit(1)
    with orm_session(cursor.connection) as session:
        return session.scalar(statement) is not None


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
        model = record_model(record_store.EMAIL_USAGE_REPORTS)
        statement = update(model).where(model.address_norm == event['address_norm'], model.result != 'ok',
            model.state.in_(('pending', 'blocked', 'local_only'))).values(state='superseded',
                updated_at=record_store._now()).execution_options(synchronize_session=False)
        with orm_session(cursor.connection) as session:
            session.execute(statement)
    rows = record_store.list_rows(record_store.EMAIL_USAGE_REPORTS, where="event_key = %s", params=(event["event_key"],), conn=cursor.connection)
    if rows:
        return rows[0]
    event_id = record_store.insert_row(record_store.EMAIL_USAGE_REPORTS, event, conn=cursor.connection)
    return record_store.get_row(record_store.EMAIL_USAGE_REPORTS, event_id, conn=cursor.connection)


def lock_legacy_allocation(address, source, *, cursor):
    spec = record_store.EMAIL_ADDRESS_ALLOCATIONS
    model = record_model(spec)
    statement = select(model).where(func.lower(model.address) == address, model.source == source).order_by(model.id).limit(1).with_for_update()
    with orm_session(cursor.connection) as session:
        row = session.scalar(statement)
        return record_store.merge_row(spec, entity_row(spec, row)) if row is not None else None


def patch_legacy_allocation(row_id, changes, *, conn):
    record_store.patch_row(record_store.EMAIL_ADDRESS_ALLOCATIONS, row_id, changes, conn=conn)


def claim_next():
    with record_store.transaction() as conn, conn.cursor() as cur:
        # 与入队一致，先锁地址再锁事件行，sending 租约可跨提交。
        model = record_model(record_store.EMAIL_USAGE_REPORTS)
        eligible = or_(model.state.in_(('pending', 'blocked')), and_(model.state == 'sending', model.lease_until <= func.now()))
        statement = select(model.id, model.address_norm).where(eligible).order_by(model.id).limit(50)
        with orm_session(conn) as session:
            candidates = [dict(row) for row in session.execute(statement).mappings()]
        for candidate in candidates:
            address = candidate["address_norm"]
            cur.execute("SELECT pg_try_advisory_xact_lock(hashtextextended(%s, 0)) AS locked", ("email-usage:" + address,))
            if not cur.fetchone()["locked"]:
                continue
            statement = select(model).where(model.id == candidate['id'], eligible).with_for_update(skip_locked=True)
            with orm_session(conn) as session:
                entity = session.scalar(statement)
                row = record_store.merge_row(record_store.EMAIL_USAGE_REPORTS, entity_row(record_store.EMAIL_USAGE_REPORTS, entity)) if entity is not None else None
            if not row:
                continue
            if row["result"] != "ok" and has_success(address, cursor=cur):
                record_store.patch_row(record_store.EMAIL_USAGE_REPORTS, row["id"], {"state": "superseded"}, conn=conn)
                continue
            model = record_model(record_store.EMAIL_USAGE_REPORTS)
            statement = select(model.id).where(model.address_norm == address, model.id != row['id'],
                model.state == 'sending', model.lease_until > func.now()).limit(1)
            with orm_session(conn) as session:
                if session.scalar(statement) is not None:
                    continue
            changes = {"state": "sending", "lease_owner": uuid.uuid4().hex,
                "lease_until": datetime.now(timezone.utc) + timedelta(seconds=_LEASE_SECONDS), "attempts": row["attempts"] + 1}
            record_store.patch_row(record_store.EMAIL_USAGE_REPORTS, row["id"], changes, conn=conn)
            return {**row, **changes}
    return None


def finish_event(event, *, delivered=False, blocked=False, local_only=False, error=None):
    with record_store.transaction() as conn, conn.cursor() as cur:
        lock_address(cur, event["address_norm"])
        model = record_model(record_store.EMAIL_USAGE_REPORTS)
        statement = select(model.id).where(model.id == event['id'], model.state == 'sending',
            model.lease_owner == event['lease_owner']).with_for_update()
        with orm_session(conn) as session:
            current = session.scalar(statement)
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
    model = record_model(record_store.EMAIL_USAGE_REPORTS)
    with record_store.transaction() as conn, orm_session(conn) as session:
        for state, amount in session.execute(select(model.state, func.count()).group_by(model.state)):
            if state in counts:
                counts[state] = int(amount)
    return counts
