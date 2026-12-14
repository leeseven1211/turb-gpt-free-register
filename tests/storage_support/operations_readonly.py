"""只读查询验收的连接目标、缺失schema与禁止写入观测。"""
from contextlib import contextmanager
from unittest.mock import patch
import psycopg
from psycopg.conninfo import make_conninfo
from core.storage import postgres, records
from tests.storage_support.isolation import require_isolated


@contextmanager
def reader_scope(*, readonly, bounded=False):
    require_isolated()
    options = '-c default_transaction_read_only=' + ('on' if readonly else 'off')
    if bounded:
        options = '-c lock_timeout=180ms ' + options
    target = make_conninfo(postgres.database_url(), options=options)
    with patch.dict('os.environ', DATABASE_URL=target):
        yield


def save_refresh_schedule(last_run):
    require_isolated()
    postgres.save_collection('scheduler_state', {'at_refresh': {'last_run_at': last_run}})


@contextmanager
def trace_read_statements():
    require_isolated()
    statements = []
    execute = psycopg.Cursor.execute

    def trace(cursor, statement, *args, **kwargs):
        text = ' '.join(str(statement).lower().split())
        verb = text.split()[0]
        statements.append({'kind': verb, 'read_only': (verb in {'select', 'with', 'show'} or text == 'set local jit = off')
                           and 'advisory' not in text and ' for update' not in text})
        return execute(cursor, statement, *args, **kwargs)

    with patch.object(psycopg.Cursor, 'execute', trace):
        yield statements


@contextmanager
def count_connection_borrows():
    require_isolated()
    calls = []
    connect = postgres.connect

    def borrow(*args, **kwargs):
        calls.append(True)
        return connect(*args, **kwargs)

    with patch.object(postgres, 'connect', borrow):
        yield calls


@contextmanager
def hold_registration_read_lock():
    require_isolated()
    with postgres.connect() as blocker:
        blocker.execute(f'SELECT id FROM {postgres.qualified(records.JOBS.name)} LIMIT 1')
        yield


def hide_optional_registration_facts():
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"ALTER TABLE {postgres.qualified('registration_attempts')} RENAME COLUMN root_job_id TO old_root_job_id")
        conn.execute(f"ALTER TABLE {postgres.qualified('operation_events')} RENAME TO hidden_operation_events")


def restore_optional_registration_facts():
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"ALTER TABLE {postgres.qualified('registration_attempts')} RENAME COLUMN old_root_job_id TO root_job_id")
        conn.execute(f"ALTER TABLE {postgres.qualified('hidden_operation_events')} RENAME TO operation_events")


def hide_projected_tasks():
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"ALTER TABLE {postgres.qualified('operation_tasks')} RENAME TO hidden_operation_tasks")


def restore_projected_tasks():
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"ALTER TABLE {postgres.qualified('hidden_operation_tasks')} RENAME TO operation_tasks")


def namespace_exists(schema):
    require_isolated(schema)
    with postgres.connect() as conn:
        return conn.execute('SELECT to_regnamespace(%s)', (schema,)).fetchone()[0]
