"""固定 SQL 形态的测试观测；仅接收计数容器和领域参数。"""
from contextlib import contextmanager
from psycopg import Cursor
from unittest.mock import patch
from tests.storage_support.isolation import require_isolated


@contextmanager
def observe_observed(statements):
    require_isolated()
    execute = Cursor.execute
    def observed(cursor, statement, *args, **kwargs):
                statements.append(str(statement).lstrip().upper().startswith("WITH "))
                return execute(cursor, statement, *args, **kwargs)
    with patch.object(Cursor, "execute", observed):
        yield
