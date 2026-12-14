"""固定数据库事实与原事务；断言和并发调度留在受测用例。"""
from contextlib import contextmanager
from contextvars import ContextVar
from core.storage.operations import settlements
from core.storage.operations import permits
from core.storage import postgres
from psycopg.rows import dict_row
from tests.storage_support.isolation import require_isolated

_cursor = ContextVar("settlement_store_isolated_facts", default=None)

@contextmanager
def transaction_1():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_1(execution, fixture_domain, permit_id, run, ticket):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"INSERT INTO {permits._permit_table(fixture_domain.permit_schema)}\n                    (permit_id,execution_key,execution_id,run_id,task_type,owner,metadata)\n                    VALUES (%s,%s,%s,%s,'plan_check',%s::jsonb,%s::jsonb)", (permit_id, permit_id, execution, int(run['id']), settlements._json(ticket['owner']), settlements._json({'settlement_ticket': ticket})))
