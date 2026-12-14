"""固定数据库事实与原事务；断言和并发调度留在受测用例。"""
from contextlib import contextmanager
from contextvars import ContextVar
from core.storage import postgres
from core.storage.operations import common
from contextlib import contextmanager
from tests.storage_support.isolation import require_isolated

_cursor = ContextVar("settlement_persistent_failures_s14_real_role_cases_4_isolated_facts", default=None)

@contextmanager
def transaction_1():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_1(fixture_execution):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT count(*) FROM {common._table('operation_settlement_receipts')} WHERE permit_id=%s AND execution_id=%s", (fixture_execution.permit_id, fixture_execution.execution_id))
    return cur.fetchone()


def read_or_mutate_2(fixture_execution):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT released_at FROM {postgres.qualified('operation_execution_permits')} WHERE permit_id=%s AND execution_id=%s", (fixture_execution.permit_id, fixture_execution.execution_id))
    return cur.fetchone()


@contextmanager
def transaction_2():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_4(fixture_execution):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT count(*) FROM {common._table('operation_settlement_receipts')} WHERE permit_id=%s AND execution_id=%s", (fixture_execution.permit_id, fixture_execution.execution_id))
    return cur.fetchone()
