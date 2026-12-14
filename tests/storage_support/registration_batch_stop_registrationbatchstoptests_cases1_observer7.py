"""固定 SQL 形态的测试观测；仅接收计数容器和领域参数。"""

from contextlib import contextmanager
from psycopg import Cursor
from unittest.mock import patch
from tests.storage_support.isolation import require_isolated
import threading


@contextmanager
def observe_execute(owner_thread, statements):
    require_isolated()
    original = Cursor.execute

    def execute(cursor, query, *args, **kwargs):
        if threading.get_ident() == owner_thread:
            statements.append(True)
        return original(cursor, query, *args, **kwargs)

    with patch.object(Cursor, "execute", execute):
        yield
