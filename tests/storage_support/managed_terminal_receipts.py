"""集合回执写入的隔离准备、真实事务与独立断言。"""
from collections import defaultdict
from contextlib import contextmanager
from unittest.mock import patch

from sqlalchemy import select

from core.storage.operations import common, managed_terminal_receipts as writer
from core.storage.operations.settlement_bulk_terminal import _record_locked_terminal_change
from core.storage.operations.settlement_identity import _identity, _thaw
from core.storage.operations.settlement_receipts import _obligations, _read_cur
from core.storage.operations.settlement_terminal_write import _finish_locked
from core.storage.operations.settlement_write_fences import (
    _first_write_fence, _lock_origin, _lock_original_managed_target, _permit_fence,
)
from core.storage.orm import runtime_access as entities
from core.storage.orm.operation_runtime_entities import OperationResource as Resource
from core.storage.orm.settlement_entities import SettlementCleanup as Cleanup, SettlementReceipt as Receipt
from tests.storage_support.isolation import require_isolated


def write_group(intents, domain):
    """用原标量锁准备授权事实，仅被测回执写入采用新集合语句。"""
    require_isolated()
    with common.settlement_scope(domain), common._connect() as connection, connection.cursor() as cursor:
        values, targets = [], []
        for intent in intents:
            origin = _identity(intent, domain)
            permit = _permit_fence(cursor, origin, domain)
            target = _lock_original_managed_target(cursor, origin)
            locked = _lock_origin(connection, cursor, origin, managed=target)
            run = _first_write_fence(cursor, intent, origin, locked_run=locked)
            result = _finish_locked(cursor, intent=intent, payload=_thaw(intent.payload),
                                    origin=origin, run=run, managed=target)
            if result is None:
                raise AssertionError('隔离准备必须使用普通受管终态')
            values.append(dict(intent=intent, origin=origin, run=result, original_permit=permit,
                               current_task_run_id=run['last_run_id'], obligations=_obligations(intent)))
            targets.append(target)
        resources = defaultdict(list)
        rows = entities.rows(connection, select(*entities.columns(Resource)).where(
            Resource.run_id.in_([value['origin']['run_id'] for value in values]),
        ).order_by(Resource.id).with_for_update())
        for row in rows:
            resources[row['run_id']].append(row)
        for value in values:
            value['resources'] = resources[value['origin']['run_id']]
        with patch.object(writer, '_statement', wraps=writer._statement) as measured:
            written = writer._write_many(connection, values, domain=domain)
        for target in targets:
            _record_locked_terminal_change(connection, target)
        acknowledgements = [_read_cur(cursor, value['intent'], value['origin']) for value in values]
        return dict(written=written, acknowledgements=acknowledgements, writes=measured.call_count)


def receipts_and_jobs(tickets, domain):
    require_isolated()
    run_ids = [ticket['run_id'] for ticket in tickets]
    with common.settlement_scope(domain), common._connect() as connection:
        receipts = entities.rows(connection, select(*entities.columns(Receipt)).where(
            Receipt.run_id.in_(run_ids)).order_by(Receipt.run_id))
        jobs = entities.rows(connection, select(*entities.columns(Cleanup)).where(
            Cleanup.run_id.in_(run_ids)).order_by(Cleanup.run_id, Cleanup.id))
    return dict(receipts=receipts, jobs=jobs)


@contextmanager
def suppress_sink(table, run_id, *, first_marker=None):
    require_isolated()
    if table not in ('operation_settlement_receipts', 'operation_settlement_cleanup'):
        raise ValueError(table)
    condition = 'NEW.run_id=' + str(int(run_id))
    if first_marker is not None:
        if first_marker != 'first' or table != 'operation_settlement_cleanup':
            raise ValueError(first_marker)
        condition += " AND NEW.payload->>'marker'='first'"
    with common._connect() as connection:
        connection.execute(f"CREATE FUNCTION {common._table('test_skip_group_receipt')}() RETURNS trigger "
            f"LANGUAGE plpgsql AS $$ BEGIN IF {condition} THEN RETURN NULL; END IF; RETURN NEW; END $$")
        connection.execute(f"CREATE TRIGGER test_skip_group_receipt BEFORE INSERT ON {common._table(table)} "
            f"FOR EACH ROW EXECUTE FUNCTION {common._table('test_skip_group_receipt')}()")
    try:
        yield
    finally:
        with common._connect() as connection:
            connection.execute(f"DROP TRIGGER test_skip_group_receipt ON {common._table(table)}")
            connection.execute(f"DROP FUNCTION {common._table('test_skip_group_receipt')}()")
