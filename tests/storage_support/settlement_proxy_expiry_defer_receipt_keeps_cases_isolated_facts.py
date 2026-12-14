"""固定数据库事实与原事务；断言和并发调度留在受测用例。"""
from contextlib import contextmanager
from contextvars import ContextVar
from contextlib import contextmanager
from core.storage import postgres
from core.storage.operations import common, permits, settlements
from tests.storage_support.isolation import require_isolated

_cursor = ContextVar("settlement_proxy_expiry_defer_receipt_keeps_cases_isolated_facts", default=None)

@contextmanager
def transaction_1():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_1(case, changed, fixture_schema):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f'UPDATE {permits._permit_table(fixture_schema)} SET owner=%s::jsonb WHERE permit_id=%s', (settlements._json(changed), case.origin['permit_id']))


@contextmanager
def transaction_2():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_3(case, stolen_token):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"UPDATE {common._table('operation_settlement_cleanup')}\n                    SET state='pending',claim_token=NULL,claim_until=NULL,next_attempt_at=now()\n                    WHERE permit_id=%s AND execution_id=%s AND state='claimed' AND claim_token=%s", (case.origin['permit_id'], case.origin['execution_id'], stolen_token))


@contextmanager
def transaction_3():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_5(case, fixture_owner, fixture_schema):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f'UPDATE {permits._permit_table(fixture_schema)} SET owner=%s::jsonb WHERE permit_id=%s', (settlements._json(fixture_owner), case.origin['permit_id']))


@contextmanager
def transaction_4():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_7(case, detail):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"UPDATE {common._table('operation_resources')} SET detail=%s::jsonb WHERE id=%s", (settlements._json(detail), case.resource['id']))
