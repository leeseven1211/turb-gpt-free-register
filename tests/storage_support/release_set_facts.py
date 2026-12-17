"""集合归还的隔离事实、执行计量与真实跨成员触发器。"""
from contextlib import contextmanager
from threading import get_ident
from unittest.mock import patch

from psycopg import sql
from sqlalchemy import select

from core.storage.operations import permits, store
from core.storage.orm import runtime_access as entities
from core.storage.orm.execution_entities import ExecutionPermit as Permit
from core.storage.orm.settlement_entities import SettlementHandoff as Handoff
from tests.storage_support.isolation import require_isolated


def group_facts(requests):
    require_isolated()
    ids = [request['ticket']['permit_id'] for request in requests]
    with store._connect() as conn:
        rows = entities.rows(conn, select(Permit.permit_id, Permit.execution_id, Permit.released_at,
            Permit.state, Permit.metadata_payload.label('metadata')).where(Permit.permit_id.in_(ids))
            .order_by(Permit.permit_id))
        handoffs = entities.rows(conn, select(*entities.columns(Handoff)).where(Handoff.permit_id.in_(ids))
            .order_by(Handoff.permit_id))
    return {'permits': rows, 'handoffs': handoffs}


@contextmanager
def measured():
    require_isolated()
    thread = get_ident()
    original_rows, original_checkout = entities.rows, permits.postgres._observed_pool_connection
    facts = {'orm_executes': 0, 'checkouts': 0}

    def rows(*args, **kwargs):
        if get_ident() == thread:
            facts['orm_executes'] += 1
        return original_rows(*args, **kwargs)

    @contextmanager
    def checkout(*args, **kwargs):
        if get_ident() == thread:
            facts['checkouts'] += 1
        with original_checkout(*args, **kwargs) as conn:
            yield conn

    with patch.object(entities, 'rows', rows), patch.object(permits.postgres, '_observed_pool_connection', checkout):
        yield facts


@contextmanager
def permit_lock(request):
    require_isolated()
    with store._connect() as conn:
        entities.first(conn, select(Permit.permit_id).where(
            Permit.permit_id == request['ticket']['permit_id']).with_for_update())
        yield


@contextmanager
def cross_member_trigger(actor, victim, *, phase):
    """另一个成员的副作用不能让已分流或已 RETURNING 的结果过时。"""
    require_isolated()
    actor_id, victim_id = actor['ticket']['permit_id'], victim['ticket']['permit_id']
    table = 'operation_settlement_handoffs' if phase == 'handoff' else 'operation_execution_permits'
    action = 'INSERT' if phase == 'handoff' else 'UPDATE'
    function, target, permits_table = (sql.SQL(store._table(value)) for value in
        ('test_cross_member_release', table, 'operation_execution_permits'))
    body = sql.SQL("""BEGIN IF NEW.permit_id={actor} THEN
        UPDATE {permits} SET released_at=now(),state='released',release_reason='wrong-member'
        WHERE permit_id={victim}; END IF; RETURN NEW; END""").format(
        actor=sql.Literal(actor_id), victim=sql.Literal(victim_id), permits=permits_table)
    if phase == 'permit':
        # AFTER STATEMENT 保证发生在所有 RETURNING 已生成之后，不能依赖 UPDATE 行顺序。
        body = sql.SQL("""BEGIN IF pg_trigger_depth()=1 THEN
            UPDATE {permits} SET release_reason='wrong-member' WHERE permit_id={victim};
            END IF; RETURN NULL; END""").format(permits=permits_table, victim=sql.Literal(victim_id))
    with store._connect() as conn:
        conn.execute(sql.SQL('CREATE FUNCTION {}() RETURNS trigger LANGUAGE plpgsql AS {}').format(function,
            sql.Literal(body.as_string(conn))))
        conn.execute(sql.SQL('CREATE TRIGGER test_cross_member_release {} {} ON {} '
            'FOR EACH {} EXECUTE FUNCTION {}()').format(
                sql.SQL('BEFORE' if phase == 'handoff' else 'AFTER'), sql.SQL(action), target,
                sql.SQL('ROW' if phase == 'handoff' else 'STATEMENT'), function))
    try:
        yield
    finally:
        with store._connect() as conn:
            conn.execute(sql.SQL('DROP TRIGGER test_cross_member_release ON {}').format(target))
            conn.execute(sql.SQL('DROP FUNCTION {}()').format(function))
