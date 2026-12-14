"""Butler 邮箱服务事实和退租意图队列的 PostgreSQL 操作。"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from sqlalchemy import and_, distinct, func, or_, select
from core.storage.orm.array_predicates import array_member
from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.session import orm_session

from core.storage import postgres as pg, records as store
from core.storage.email.collections import insert_many, patch_many
from core.storage.email.local_inventory import TABLES

_TABLE = store.EMAIL_SERVICE_SYNC


def events_by_key(keys, *, conn):
    return {row['event_key']: row for row in store.list_rows(_TABLE,
        where='event_key=ANY(%s)', params=(keys,), conn=conn)}


def event_by_key(event_key, *, conn):
    return store.get_row_by(_TABLE, 'event_key', event_key, conn=conn)


def insert_events(events, *, conn):
    return insert_many(conn, _TABLE, events, conflict_key='event_key')


def insert_event(event, *, conn):
    event_id = store.insert_row(_TABLE, event, conn=conn)
    return store.get_row(_TABLE, event_id, conn=conn)


def read_fixed_profile(profile_id, *, conn):
    return store.get_row(store.EMAIL_INBOX_PROFILES, int(profile_id), conn=conn)


def read_fixed_profiles(profile_ids, *, conn):
    return {row['id']: row for row in store.list_rows(store.EMAIL_INBOX_PROFILES,
        where='id=ANY(%s)', params=([int(value) for value in profile_ids],), conn=conn)}


def patch_pool_rows(source, patches, *, conn):
    patch_many(conn, TABLES[source], patches)


def patch_pool_row(source, row_id, patch, *, conn):
    store.patch_row(TABLES[source], row_id, patch, conn=conn)


def read_latest_event(source, address):
    rows = store.list_rows(_TABLE, where='source=%s AND address_norm=%s', params=(source, address),
                           order_by='id DESC', limit=1)
    return rows[0] if rows else None


def list_events(limit):
    return store.list_rows(_TABLE, order_by="CASE WHEN state IN ('pending','sending','blocked') THEN 0 ELSE 1 END, id DESC",
                           limit=limit)


def summary():
    counts = {state: 0 for state in ('pending', 'sending', 'delivered', 'blocked', 'local_only')}
    model = record_model(_TABLE)
    with store.transaction() as conn, orm_session(conn) as session:
        for state, amount in session.execute(select(model.state, func.count()).group_by(model.state)):
            if state in counts:
                counts[state] = int(amount)
    return counts


def pending_count(source, addresses, *, cur):
    model = record_model(_TABLE)
    statement = select(func.count(distinct(model.address_norm))).where(model.source == source, model.kind == 'import',
        model.state.not_in(('delivered', 'local_only')), array_member(model.address_norm, addresses))
    with orm_session(cur.connection) as session:
        return int(session.scalar(statement))


def retry_event(source, address, kind):
    with store.transaction() as conn:
        rows = store.list_rows(_TABLE, where='source=%s AND address_norm=%s AND kind=%s',
            params=(source, address, kind), order_by='id DESC', limit=1, conn=conn)
        if not rows:
            return False
        store.get_row(TABLES[source], rows[0]['pool_id'], conn=conn, for_update=True)
        row = store.get_row(_TABLE, rows[0]['id'], conn=conn, for_update=True)
        if row['state'] in {'sending', 'delivered', 'local_only'}:
            return True
        changes = {'state': 'pending', 'next_attempt_at': None, 'error_code': None}
        # 尚未建立连接的意图可首次补齐连接；已固定的原连接永不改绑。
        if kind == 'return' and row.get('error_code') in {'fixed_route_unavailable', 'acquisition_required'}:
            profile = store.get_row(store.EMAIL_INBOX_PROFILES, row['profile_id'], conn=conn) if row.get('profile_id') else None
            if (not profile or profile.get('state') != 'active' or profile.get('connector') != 'forward_butler'
                    or not (row['payload'].get('acquisition_id') or row['payload'].get('lease_id'))):
                changes.update(state='blocked', error_code=row['error_code'])
        store.patch_row(_TABLE, row['id'], changes, conn=conn)
        _update_pool(row, changes['state'], changes.get('error_code'), conn=conn)
    return True


def _update_pool(event, state, error, *, conn):
    row = store.get_row(TABLES[event['source']], event['pool_id'], conn=conn, for_update=True)
    if event['kind'] == 'return':
        if row:
            store.patch_row(TABLES[event['source']], row['id'],
                {'return_sync_state': state, 'return_sync_error': error}, conn=conn)
        return
    if row and row.get('status') == 'pending_sync':
        store.patch_row(TABLES[event['source']], row['id'],
            {'service_sync_state': state, 'service_sync_error': error}, conn=conn)


def claim_next():
    model = record_model(_TABLE)
    eligible = or_(and_(model.kind == 'import', model.state.in_(('pending', 'blocked'))),
        and_(model.state == 'pending', or_(model.next_attempt_at.is_(None), model.next_attempt_at <= func.now())),
        and_(model.state == 'sending', model.lease_until <= func.now()))
    statement = select(model).where(eligible).order_by(model.id).limit(1).with_for_update(skip_locked=True)
    with store.transaction() as conn:
        with orm_session(conn) as session:
            entity = session.scalar(statement)
            row = store.merge_row(_TABLE, entity_row(_TABLE, entity)) if entity is not None else None
        if not row:
            return None
        changes = {'state': 'sending', 'lease_owner': uuid.uuid4().hex,
                   'lease_until': datetime.now(timezone.utc) + timedelta(seconds=120), 'attempts': row['attempts'] + 1}
        store.patch_row(_TABLE, row['id'], changes, conn=conn)
        return {**row, **changes}


def lock_finish_target(event, *, conn, cur):
    if event.get('as_registered'):
        from core.storage.email.validity import lock_email_validity
        lock_email_validity(conn, shared=True)
    # 与库存结果及管理操作一致：先锁池行，事件锁最后获取。
    row = store.get_row(TABLES[event['source']], event['pool_id'], conn=conn, for_update=True)
    if event.get('as_registered'):
        store.advisory_xact_lock(conn, 'registered-account:' + event['address_norm'])
    model = record_model(_TABLE)
    statement = select(model.id).where(model.id == event['id'], model.state == 'sending',
        model.lease_owner == event['lease_owner']).with_for_update()
    with orm_session(conn) as session:
        return session.scalar(statement) is not None, row


def finish_event(event, state, error, status_code, *, delivered, conn):
    _update_pool(event, state, error, conn=conn)
    delay = 5 if error == 'registration_active' else min(3600, 5 * 2 ** min(event['attempts'], 10))
    store.patch_row(_TABLE, event['id'], {'state': state, 'error_code': error,
        'error_status_code': status_code if type(status_code) is int else None,
        'lease_owner': None, 'lease_until': None,
        'next_attempt_at': datetime.now(timezone.utc) + timedelta(seconds=delay) if state == 'pending' else None,
        'delivered_at': datetime.now(timezone.utc) if delivered else None}, conn=conn)


def lock_return_pool(event, *, conn):
    pool = store.get_row(TABLES[event['source']], event['pool_id'], conn=conn, for_update=True)
    store.advisory_xact_lock(conn, 'registered-account:' + event['address_norm'])
    store.advisory_xact_lock(conn, 'email-usage:' + event['address_norm'])
    return pool


def registered_account(address, *, conn):
    return store.get_row_by(store.ACCOUNTS, 'email', address, lower=True, conn=conn)
