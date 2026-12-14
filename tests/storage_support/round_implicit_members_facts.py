"""有限数据库事实与原事务作用域；用例保留独立断言。"""
from contextlib import contextmanager
from contextvars import ContextVar
from core.storage.operations import bulk_common as common
from tests.storage_support.isolation import require_isolated

_cursor = ContextVar("round_implicit_members_facts_cursor", default=None)


@contextmanager
def scope_1():
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def initial_round_cancelled_filter_includes_materialized_and_implicit_members_facts_1():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT count(*) AS count FROM {common.table('operation_runs')}")
    return cur.fetchone()
