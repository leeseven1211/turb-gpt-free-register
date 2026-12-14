"""有限数据库事实与原事务作用域；用例保留独立断言。"""
from psycopg.rows import dict_row
from core.storage import postgres
from core.storage.operations import common
from contextlib import contextmanager
from contextvars import ContextVar
from contextlib import contextmanager
from tests.storage_support.isolation import require_isolated
_cursor = ContextVar('settlement_proxy_expiry_facts_cursor', default=None)

@contextmanager
def scope_5():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)

def _resource_job_facts_5(case):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT * FROM {common._table('operation_settlement_cleanup')}\n                    WHERE permit_id=%s AND execution_id=%s AND action_kind='resource_release'\n                    ORDER BY id", (case.origin['permit_id'], case.origin['execution_id']))
    return cur.fetchall()

@contextmanager
def scope_7():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)

def _make_due_facts_7(case):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"UPDATE {common._table('operation_settlement_cleanup')}\n                    SET next_attempt_at=now() WHERE permit_id=%s AND execution_id=%s\n                    AND state='pending'", (case.origin['permit_id'], case.origin['execution_id']))


def live_superseded_kind_cannot_authorize_new_proxy_resource_cas_facts_9(original):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"UPDATE {common._table('operation_settlement_dispositions')}\n                    SET disposition_kind='live_superseded' WHERE id=%s", (original['id'],))


def real_role_denied_resource_update_preserves_original_then_recovers_facts_11():
    require_isolated()
    cur = _cursor.get()
    cur.execute('SELECT rolsuper OR rolcreaterole FROM pg_roles WHERE rolname=current_user')
    return cur.fetchone()


def invalidate_claim_facts_13(job, stolen_token):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"UPDATE {common._table('operation_settlement_cleanup')}\n                        SET claim_token=%s WHERE id=%s AND claim_token=%s AND state='claimed'", (stolen_token, job['id'], job['claim_token']))
    return cur.rowcount
