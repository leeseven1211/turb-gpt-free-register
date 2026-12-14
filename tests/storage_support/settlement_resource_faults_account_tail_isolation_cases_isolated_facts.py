"""固定数据库事实与原事务；断言和并发调度留在受测用例。"""
from contextlib import contextmanager
from contextvars import ContextVar
from psycopg.rows import dict_row
from core.storage import postgres
from core.storage.operations import permits
from tests.storage_support.isolation import require_isolated

_cursor = ContextVar("settlement_resource_faults_account_tail_isolation_cases_isolated_facts", default=None)

@contextmanager
def transaction_1():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_1(execution, fixture_schema):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f'SELECT * FROM {permits._permit_table(fixture_schema)} WHERE permit_id=%s AND execution_id=%s', (execution.permit_id, execution.execution_id))
    return cur.fetchone()
