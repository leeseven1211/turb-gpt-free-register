"""固定数据库事实与原事务；断言和并发调度留在受测用例。"""
from contextlib import contextmanager
from contextvars import ContextVar
from core.storage.operations import common
from core.storage import postgres
from psycopg.rows import dict_row
from tests.storage_support.isolation import require_isolated

_cursor = ContextVar("settlement_recovery_postgres_isolated_facts", default=None)

@contextmanager
def transaction_1():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_1(ticket):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT id FROM {common._table('operation_runs')} WHERE id=%s FOR UPDATE", (ticket['run_id'],))


def read_or_mutate_2():
    require_isolated()
    cur = _cursor.get()
    cur.execute("SET LOCAL lock_timeout='500ms'")


def read_or_mutate_3(ticket):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT id FROM {common._table('operation_tasks')} WHERE id=%s FOR UPDATE", (ticket['task_id'],))


@contextmanager
def transaction_2():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_5(ticket):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"UPDATE {common._table('operation_runs')} SET execution_id='successor' WHERE id=%s", (ticket['run_id'],))
