"""父任务收口的固定竞争与写失败注入；观测只返回有限事实。"""
from contextlib import contextmanager
from unittest.mock import patch
from psycopg import Cursor
from tests.storage_support.isolation import require_isolated


@contextmanager
def signal_parent_lock(observed):
    require_isolated()
    original = Cursor.execute

    def measured(cursor, query, params=None, **kwargs):
        if "WHERE id=ANY(%s) ORDER BY id FOR UPDATE" in str(query) and "operation_runs" in str(query):
            observed.set()
        return original(cursor, query, params, **kwargs)

    with patch.object(Cursor, "execute", measured):
        yield


@contextmanager
def fail_parent_projection():
    require_isolated()
    original = Cursor.execute

    def measured(cursor, query, params=None, **kwargs):
        if "UPDATE" in str(query) and "operation_tasks" in str(query) and "next_actions=s.actions" in str(query):
            raise RuntimeError("isolated parent task failure")
        return original(cursor, query, params, **kwargs)

    with patch.object(Cursor, "execute", measured):
        yield
