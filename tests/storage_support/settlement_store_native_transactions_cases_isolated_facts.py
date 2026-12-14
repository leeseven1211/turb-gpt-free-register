"""固定数据库事实与原事务；断言和并发调度留在受测用例。"""
from contextlib import contextmanager
from contextvars import ContextVar
from contextlib import contextmanager
from core.storage.operations import common
from core.storage import postgres
from psycopg.rows import dict_row
from tests.storage_support.isolation import require_isolated

_cursor = ContextVar("settlement_store_native_transactions_cases_isolated_facts", default=None)

@contextmanager
def transaction_1():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_1(run):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT count(*) n FROM {common._table('operation_events')} WHERE run_id=%s AND event_type='run.success'", (run['id'],))
    return cur.fetchone()
