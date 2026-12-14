"""有限数据库事实与原事务作用域；用例保留独立断言。"""
from psycopg.rows import dict_row
from core.storage import postgres
from core.storage.operations import common
from contextlib import contextmanager
from contextvars import ContextVar
from tests.storage_support.isolation import require_isolated
_cursor = ContextVar('settlement_dependencies_facts_cursor', default=None)

@contextmanager
def scope_1():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)

def _dependencies_facts_1():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT * FROM {common._table('operation_task_dependencies')} ORDER BY id")
    return cur.fetchall()


def _counts_facts_3():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT count(*) AS n FROM {common._table('operation_tasks')}")
    return cur.fetchone()

def _counts_facts_4(parent):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT count(*) AS n FROM {common._table('operation_runs')} WHERE task_id=%s", (parent['id'],))
    return cur.fetchone()

def _counts_facts_5(child):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT count(*) AS n FROM {common._table('operation_events')} WHERE run_id=%s AND event_type='run.success'", (child['run']['id'],))
    return cur.fetchone()


def s11_fast_child_projection_interruption_and_parent_continuation_ack_loss_facts_7(edge):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"UPDATE {common._table('operation_task_dependencies')} SET next_attempt_at=now() WHERE id=%s", (edge['id'],))


def s11_child_after_waiting_edge_retries_exact_ready_projection_after_commit_facts_9(child):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT event_uuid FROM {common._table('operation_events')} WHERE run_id=%s AND event_type='run.success'", (child['run']['id'],))
    return cur.fetchall()
