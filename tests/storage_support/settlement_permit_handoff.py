"""精确移交归还的隔离事实、真实触发器及提交结果屏障。"""
from contextlib import contextmanager
from threading import get_ident
from unittest.mock import patch

from psycopg import Connection, Cursor
from sqlalchemy import select

from core.storage.operations import permits, store
from core.storage.orm import runtime_access as entities
from core.storage.orm.execution_entities import ExecutionPermit as Permit
from core.storage.orm.settlement_entities import SettlementHandoff as Handoff
from tests.storage_support.isolation import require_isolated


def facts(ticket):
    require_isolated()
    with store._connect() as conn:
        permit = entities.first(conn, select(Permit.released_at, Permit.state, Permit.metadata_payload.label('metadata'))
            .where(Permit.permit_id == ticket['permit_id']))
        handoffs = entities.rows(conn, select(*entities.columns(Handoff)).where(Handoff.permit_id == ticket['permit_id']))
    return {'permit': permit, 'handoffs': handoffs}



@contextmanager
def measured():
    require_isolated()
    thread, original, opened = get_ident(), Cursor.execute, permits.postgres._observed_pool_connection
    result = {'queries': 0, 'checkouts': 0}

    def execute(cursor, query, params=None, **kwargs):
        if get_ident() == thread:
            result['queries'] += 1
        return original(cursor, query, params, **kwargs)

    @contextmanager
    def checkout(*args, **kwargs):
        if get_ident() == thread:
            result['checkouts'] += 1
        with opened(*args, **kwargs) as conn:
            yield conn

    with patch.object(Cursor, 'execute', execute), patch.object(permits.postgres, '_observed_pool_connection', checkout):
        yield result


@contextmanager
def altered_sink(kind):
    require_isolated()
    target, action = ('operation_execution_permits', 'UPDATE') if kind == 'permit_suppressed' else (
        'operation_settlement_handoffs', 'INSERT')
    body = 'RETURN NULL;'
    if kind == 'handoff_corrupt_owner':
        body = "NEW.owner = '{\"pid\":true}'::jsonb; RETURN NEW;"
    elif kind == 'handoff_changes_permit':
        body = (f"UPDATE {store._table('operation_execution_permits')} SET metadata="
                "jsonb_set(metadata,'{settlement_ticket,owner,pid}','true'::jsonb) "
                "WHERE permit_id=NEW.permit_id; RETURN NEW;")
    elif kind in ('handoff_adds_blocker', 'handoff_releases_and_adds_blocker'):
        body = (f"INSERT INTO {store._table('operation_settlement_cleanup')} "
                "(receipt_id,domain_id,run_id,run_uuid,execution_id,permit_id,action_kind,resource_identity,payload,blocks_permit) "
                f"SELECT NEW.receipt_id,NEW.domain_id,r.run_id,NEW.run_uuid,NEW.execution_id,NEW.permit_id,"
                f"'resource_release','handoff-trigger-block','{{}}'::jsonb,true FROM {store._table('operation_settlement_receipts')} r "
                "WHERE r.id=NEW.receipt_id; RETURN NEW;")
        if kind == 'handoff_releases_and_adds_blocker':
            body = (f"UPDATE {store._table('operation_execution_permits')} SET released_at=now() "
                    "WHERE permit_id=NEW.permit_id; " + body)
    with store._connect() as conn:
        conn.execute(f"CREATE FUNCTION {store._table('test_release_handoff_trigger')}() RETURNS trigger "
                     f"LANGUAGE plpgsql AS $$ BEGIN {body} END $$")
        conn.execute(f"CREATE TRIGGER test_release_handoff_trigger BEFORE {action} ON {store._table(target)} "
                     f"FOR EACH ROW EXECUTE FUNCTION {store._table('test_release_handoff_trigger')}()")
    try:
        yield
    finally:
        with store._connect() as conn:
            conn.execute(f"DROP TRIGGER test_release_handoff_trigger ON {store._table(target)}")
            conn.execute(f"DROP FUNCTION {store._table('test_release_handoff_trigger')}()")


@contextmanager
def lost_commit_ack(*, committed):
    require_isolated()
    thread, original, fired = get_ident(), Connection.commit, False

    def commit(conn):
        nonlocal fired
        if get_ident() != thread or fired:
            return original(conn)
        fired = True
        if committed:
            original(conn)
        else:
            conn.rollback()
        raise RuntimeError('合成移交归还提交回执丢失')

    with patch.object(Connection, 'commit', commit):
        yield


@contextmanager
def permit_share(ticket):
    require_isolated()
    with store._connect() as conn:
        entities.first(conn, select(Permit.permit_id).where(Permit.permit_id == ticket['permit_id']).with_for_update(read=True))
        yield
