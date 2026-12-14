"""固定 SQL 形态的测试观测；仅接收计数容器和领域参数。"""

from contextlib import contextmanager
from psycopg import Cursor
from unittest.mock import patch
from tests.storage_support.isolation import require_isolated
from core.storage.operations import store


@contextmanager
def observe_fail_event():
    require_isolated()
    execute = Cursor.execute

    def fail_event(cursor, query, *args, **kwargs):
        if str(query).lstrip().startswith(f"INSERT INTO {store._table('operation_events')}"):
            raise RuntimeError("synthetic enqueue failure")
        return execute(cursor, query, *args, **kwargs)

    with patch.object(Cursor, "execute", fail_event):
        yield
