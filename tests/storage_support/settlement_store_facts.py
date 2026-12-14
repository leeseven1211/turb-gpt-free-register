"""有限数据库事实与原事务作用域；用例保留独立断言。"""
from core.storage import postgres
from psycopg.rows import dict_row
from contextlib import contextmanager
from contextvars import ContextVar
from contextlib import contextmanager
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated

_cursor = ContextVar("settlement_store_facts_cursor", default=None)


@contextmanager
def scope_1():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def _transition_counts_facts_1(run_id):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f'''SELECT
                    (SELECT count(*) FROM {common._table('operation_settlement_receipts')} WHERE run_id=%s) receipts,
                    (SELECT count(*) FROM {common._table('operation_events')} WHERE run_id=%s
                       AND (event_type='run.requeued' OR event_type IN
                         ('run.success','run.failed','run.cancelled','run.stopped','run.attention_required'))) transitions,
                    (SELECT count(*) FROM {common._table('operation_settlement_cleanup')} WHERE run_id=%s) cleanups''',
                    (run_id,run_id,run_id))
    return cur.fetchone()
