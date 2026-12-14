"""固定数据库事实与原事务；断言和并发调度留在受测用例。"""
from contextlib import contextmanager
from contextvars import ContextVar
from core.storage.operations import common
from core.storage import postgres
from psycopg.rows import dict_row
from tests.storage_support.isolation import require_isolated

_cursor = ContextVar("settlement_store_native_generations_cases_isolated_facts", default=None)

@contextmanager
def transaction_1():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_1(new_execution, run):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"UPDATE {common._table('operation_runs')} SET execution_id=%s WHERE id=%s", (new_execution, run['id']))


def read_or_mutate_2(new_token, run):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"UPDATE {common._table('account_operation_leases')} SET lease_token=%s WHERE run_id=%s", (new_token, run['id']))


@contextmanager
def transaction_2():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_4(token):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT count(*) n FROM {common._table('account_operation_leases')} WHERE lease_token=%s", (token,))
    return cur.fetchone()


def read_or_mutate_5(account_id, run):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"INSERT INTO {common._table('account_operation_leases')}\n                    (account_id,resource_family,run_id,lease_token,expires_at)\n                    VALUES (%s,'unit',%s,'successor-token',now()+interval '10 minutes')", (account_id, run['id']))


@contextmanager
def transaction_3():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_7(run):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT lease_token FROM {common._table('account_operation_leases')} WHERE run_id=%s", (run['id'],))
    return cur.fetchone()


@contextmanager
def transaction_4():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_9(receipt):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT * FROM {common._table('operation_settlement_cleanup')}\n                    WHERE receipt_id=%s AND action_kind='dependency_ready' ", (receipt['receipt_id'],))
    return cur.fetchone()


@contextmanager
def transaction_5():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_11(child):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT status FROM {common._table('operation_task_dependencies')}\n                    WHERE child_source_id=%s", (str(child['id']),))
    return cur.fetchone()
