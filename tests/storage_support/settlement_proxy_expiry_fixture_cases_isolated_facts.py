"""固定数据库事实与原事务；断言和并发调度留在受测用例。"""
from contextlib import contextmanager
from contextvars import ContextVar
from contextlib import contextmanager
from core.storage import postgres
from core.storage.operations import permits, settlements
from tests.storage_support.isolation import require_isolated

_cursor = ContextVar("settlement_proxy_expiry_fixture_cases_isolated_facts", default=None)

@contextmanager
def transaction_1():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_1(execution_id, fixture_owner, fixture_schema, origin, run):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"INSERT INTO {permits._permit_table(fixture_schema)}\n                (permit_id,execution_key,execution_id,run_id,task_type,owner,metadata)\n                VALUES (%s,%s,%s,%s,'plan_check',%s::jsonb,%s::jsonb)", (origin['permit_id'], f"operation_run:{run['id']}", execution_id, run['id'], settlements._json(fixture_owner), settlements._json({'settlement_ticket': origin})))
