"""固定数据库事实与原事务；断言和并发调度留在受测用例。"""
from contextlib import contextmanager
from contextvars import ContextVar
from core.storage import postgres
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated

_cursor = ContextVar("settlement_proxy_expiry_terminal_permit_owner_cases_isolated_facts", default=None)

@contextmanager
def transaction_1():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_1(original):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"UPDATE {common._table('operation_settlement_dispositions')}\n                    SET disposition_kind='orphan_recovery' WHERE id=%s", (original['id'],))


@contextmanager
def transaction_2():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_3(failed_job):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT EXTRACT(EPOCH FROM (next_attempt_at-now())) FROM {common._table('operation_settlement_cleanup')} WHERE id=%s", (failed_job['id'],))
    return cur.fetchone()
