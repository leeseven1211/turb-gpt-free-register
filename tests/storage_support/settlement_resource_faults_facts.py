"""有限数据库事实与原事务作用域；用例保留独立断言。"""
from core.storage import postgres
from psycopg.rows import dict_row
from core.storage.operations import common
from contextlib import contextmanager
from contextvars import ContextVar
from contextlib import contextmanager
from tests.storage_support.isolation import require_isolated
_cursor = ContextVar('settlement_resource_faults_facts_cursor', default=None)

@contextmanager
def scope_3():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)

def _lease_row_facts_3(run_id):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT * FROM {common._table('account_operation_leases')} WHERE run_id=%s", (run_id,))
    return cur.fetchone()

@contextmanager
def scope_5():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)

def _one_terminal_facts_5(execution):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT count(*) FROM {common._table('operation_settlement_receipts')} WHERE permit_id=%s AND execution_id=%s", (execution.permit_id, execution.execution_id))
    return cur.fetchone()

def _one_terminal_facts_6(execution):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT count(*) FROM {common._table('operation_events')} WHERE run_id=%s AND event_type IN ('run.success','run.attention_required')", (execution.claimed_run['id'],))
    return cur.fetchone()


def read_state_facts_8(run_id):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT state FROM {common._table('operation_resources')} WHERE run_id=%s", (run_id,))
    return cur.fetchone()
