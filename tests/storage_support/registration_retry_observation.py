"""注册补全收口的固定队列锁顺序与写失败注入。"""
from contextlib import contextmanager
from unittest.mock import patch
from psycopg import Cursor
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated


@contextmanager
def queue_lock_signal(event, *, phase):
    require_isolated()
    original = Cursor.execute

    def observed(cursor, query, params=None, **kwargs):
        statement = str(query)
        is_insert = statement.startswith(f"INSERT INTO {store._table('operation_projection_queue')}")
        if phase == "before_insert" and is_insert:
            event.set()
        if phase == "legacy_refresh" and "pg_advisory_xact_lock" in statement:
            event.set()
        result = original(cursor, query, params, **kwargs)
        if phase == "after_insert" and is_insert:
            event.set()
        if phase == "legacy_refresh" and statement.lstrip().startswith(f"UPDATE {store._table('operation_batches')}"):
            event.set()
        return result

    with patch.object(Cursor, "execute", observed):
        yield


@contextmanager
def supersede_parent_before_lock(pair, newer):
    require_isolated()
    original = Cursor.execute
    changed = False

    def supersede(cursor, query, params=None, **kwargs):
        nonlocal changed
        if (not changed and str(query).startswith(f"SELECT id FROM {store._table('operation_runs')}")
                and "FOR UPDATE" in str(query)):
            changed = True
            with store._connect() as other, other.cursor() as cur:
                cur.execute(f"UPDATE {store._table('operation_tasks')} SET last_run_id=%s WHERE id=%s",
                            (newer["id"], pair["parent"]["id"]))
        return original(cursor, query, params, **kwargs)

    with patch.object(Cursor, "execute", supersede):
        yield


@contextmanager
def fail_completion_event():
    require_isolated()
    original = Cursor.execute

    def fail(cursor, query, params=None, **kwargs):
        if str(query).startswith(f"INSERT INTO {store._table('operation_events')}"):
            raise RuntimeError("isolated registration event failure")
        return original(cursor, query, params, **kwargs)

    with patch.object(Cursor, "execute", fail):
        yield
