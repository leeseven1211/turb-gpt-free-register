"""固定数据库事实与原事务；断言和并发调度留在受测用例。"""
from contextlib import contextmanager
from contextvars import ContextVar
from core.storage.operations import common
from core.storage import postgres
from psycopg.rows import dict_row
from tests.storage_support.isolation import require_isolated

_cursor = ContextVar("settlement_store_native_domains_cases_isolated_facts", default=None)

@contextmanager
def transaction_1():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_1(batch):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"UPDATE {common._table('operation_runs')} run\n                    SET data=run.data || jsonb_build_object('bulk_target_round_id',link.target_round_id)\n                    FROM {common._table('operation_batch_run_links')} link\n                    WHERE link.run_id=run.id AND run.batch_id=%s", (batch['id'],))


def read_or_mutate_2(batch):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT task.*,link.target_round_id FROM {common._table('operation_tasks')} task\n                    JOIN {common._table('operation_batch_run_links')} link ON link.task_id=task.id\n                    WHERE task.batch_id=%s", (batch['id'],))
    return cur.fetchone()


@contextmanager
def transaction_2():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_4(target_id):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT source_revision FROM {common._table('operation_batch_target_rounds')} WHERE id=%s", (target_id,))
    return cur.fetchone()


@contextmanager
def transaction_3():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_6(target_id):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT source_revision,chain_state FROM {common._table('operation_batch_target_rounds')} WHERE id=%s", (target_id,))
    return cur.fetchone()


def read_or_mutate_7(before, target_id):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT count(*) n FROM {common._table('operation_projection_outbox')}\n                    WHERE target_round_id=%s AND source_revision=%s AND event_kind='fact_changed' ", (target_id, before + 1))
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


def read_or_mutate_9(fixture_domain):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"UPDATE {common._table('operation_settlement_domains')} SET schema_version=999 WHERE domain_id=%s", (fixture_domain.domain_id,))


@contextmanager
def transaction_5():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def read_or_mutate_11(worker_pid):
    require_isolated()
    cur = _cursor.get()
    cur.execute('SELECT wait_event_type FROM pg_stat_activity WHERE pid=%s', (worker_pid[0],))
    return cur.fetchone()
