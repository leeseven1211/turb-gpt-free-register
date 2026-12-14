"""固定数据库事实与原事务；断言和并发调度留在受测用例。"""
from contextlib import contextmanager
from contextvars import ContextVar
from core.storage.operations import common, settlements
from core.storage.operations import permits
from core.storage import postgres
from tests.storage_support.isolation import require_isolated

_cursor = ContextVar("settlement_store_native_sms_cases_isolated_facts", default=None)

@contextmanager
def transaction_1():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_1(fixture_schema, origin, owner):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f'UPDATE {permits._permit_table(fixture_schema)}\n                    SET owner=%s::jsonb,metadata=%s::jsonb WHERE permit_id=%s', (settlements._json(owner), settlements._json({'settlement_ticket': origin}), origin['permit_id']))


@contextmanager
def transaction_2():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_3(fixture_schema, origin, owner):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f'UPDATE {permits._permit_table(fixture_schema)}\n                    SET owner=%s::jsonb,metadata=%s::jsonb WHERE permit_id=%s', (settlements._json(owner), settlements._json({'settlement_ticket': origin}), origin['permit_id']))


@contextmanager
def transaction_3():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_5(resource, state):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"UPDATE {common._table('operation_resources')}\n                                SET state=%s WHERE id=%s", (state, resource['id']))
