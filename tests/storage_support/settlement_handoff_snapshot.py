"""移交与清理快照组合的隔离断言、连接计量和写入抑制。"""
from contextlib import contextmanager
from unittest.mock import patch

from sqlalchemy import select

from core.storage.operations import common, settlement_reconciliation, store
from core.storage.orm import runtime_access as entities
from core.storage.orm.execution_entities import ExecutionPermit as Permit
from core.storage.orm.settlement_entities import SettlementHandoff as Handoff
from tests.storage_support.isolation import require_isolated


def facts(ticket):
    require_isolated()
    with store._connect() as conn:
        handoffs = entities.rows(conn, select(*entities.columns(Handoff)).where(
            Handoff.permit_id == ticket['permit_id']))
        permit = entities.first(conn, select(Permit.released_at).where(
            Permit.permit_id == ticket['permit_id']))
    return {'handoffs': handoffs, 'released_at': permit['released_at']}


@contextmanager
def measured():
    """只暴露次数及同连接判断，不向测试层泄漏连接。"""
    require_isolated()
    result = {'connections': 0, 'snapshots': 0, 'same_connection': True}
    opened = []
    original, original_snapshot = common._connect, settlement_reconciliation.cleanup_blocks_permit

    @contextmanager
    def connect():
        result['connections'] += 1
        with original() as conn:
            opened.append(conn)
            try:
                yield conn
            finally:
                opened.pop()

    def snapshot(*args, **kwargs):
        result['snapshots'] += 1
        result['same_connection'] &= bool(opened and kwargs.get('conn') is opened[-1])
        return original_snapshot(*args, **kwargs)

    with patch.object(common, '_connect', connect), \
            patch.object(settlement_reconciliation, 'cleanup_blocks_permit', snapshot):
        yield result


@contextmanager
def suppress_handoff():
    require_isolated()
    with store._connect() as conn:
        conn.execute(f"CREATE FUNCTION {store._table('test_skip_handoff')}() RETURNS trigger "
                     "LANGUAGE plpgsql AS 'BEGIN RETURN NULL; END'")
        conn.execute(f"CREATE TRIGGER test_skip_handoff BEFORE INSERT ON "
                     f"{store._table('operation_settlement_handoffs')} FOR EACH ROW "
                     f"EXECUTE FUNCTION {store._table('test_skip_handoff')}()")
    try:
        yield
    finally:
        with store._connect() as conn:
            conn.execute(f"DROP TRIGGER test_skip_handoff ON {store._table('operation_settlement_handoffs')}")
            conn.execute(f"DROP FUNCTION {store._table('test_skip_handoff')}()")


@contextmanager
def fail_after_snapshot():
    require_isolated()
    original = settlement_reconciliation.cleanup_blocks_permit

    def failed(*args, **kwargs):
        original(*args, **kwargs)
        raise RuntimeError('模拟快照返回前失败')

    with patch.object(settlement_reconciliation, 'cleanup_blocks_permit', failed):
        yield
