"""固定数据库事实与原事务；断言和并发调度留在受测用例。"""
from contextlib import contextmanager
from contextvars import ContextVar
from core.storage.operations import common
from core.storage.operations import permits
from core.storage import postgres
from psycopg.rows import dict_row
from tests.storage_support.isolation import require_isolated

_cursor = ContextVar("settlement_store_native_dispositions_cases_isolated_facts", default=None)

@contextmanager
def transaction_1():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_1(fixture_schema, origin):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"UPDATE {permits._permit_table(fixture_schema)} SET released_at=now(),state='released' WHERE permit_id=%s", (origin['permit_id'],))


def read_or_mutate_2(origin):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"UPDATE {common._table('operation_settlement_cleanup')} SET next_attempt_at=now() WHERE permit_id=%s", (origin['permit_id'],))
