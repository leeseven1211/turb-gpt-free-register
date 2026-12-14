"""固定数据库事实与原事务；断言和并发调度留在受测用例。"""
from contextlib import contextmanager
from contextvars import ContextVar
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


@contextmanager
def synchronize_first_receipt_read():
    """使两个真实事务在首次回执读之前会合，游标不离开数据层。"""
    import threading
    from unittest.mock import patch
    from core.storage.operations import settlement_receipts, settlements
    require_isolated()
    barrier, seen, lock = threading.Barrier(2), set(), threading.Lock()
    original = settlements._read_cur
    def synchronized(cursor, *args, **kwargs):
        with lock:
            first = threading.get_ident() not in seen
            seen.add(threading.get_ident())
        if first:
            barrier.wait(timeout=5)
        return original(cursor, *args, **kwargs)
    with patch.object(settlement_receipts, "_read_cur", synchronized):
        yield
