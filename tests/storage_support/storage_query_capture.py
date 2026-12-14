"""独立 DBAPI 语句计数，保留调用时序与查询正文观测。"""

from tests.storage_support.isolation import require_isolated
from contextlib import contextmanager
from unittest.mock import patch


@contextmanager
def executed_sql():
    """观察可组合 SQL 的真实文本，并保持每条语句都实际执行。"""
    import psycopg

    require_isolated()
    statements = []
    original = psycopg.Cursor.execute

    def execute(cursor, query, *args, **kwargs):
        statements.append(query if isinstance(query, str) else query.as_string(cursor.connection))
        return original(cursor, query, *args, **kwargs)

    with patch.object(psycopg.Cursor, "execute", execute):
        yield statements


@contextmanager
def bound_statements():
    """保留原始参数对象，供查询数量、分页和聚合断言独立检查。"""
    import psycopg

    require_isolated()
    statements = []
    original = psycopg.Cursor.execute

    def execute(cursor, query, params=None, **kwargs):
        statements.append((str(query), params))
        return original(cursor, query, params, **kwargs)

    with patch.object(psycopg.Cursor, "execute", execute):
        yield statements


class QueryCounter:
    def __init__(self):
        self.count = 0
        self.queries = []

    def __enter__(self):
        require_isolated()
        import psycopg

        self._original = psycopg.Cursor.execute
        counter = self

        def execute(cursor, query, params=None, **kwargs):
            counter.count += 1
            counter.queries.append(str(query))
            return counter._original(cursor, query, params, **kwargs)

        psycopg.Cursor.execute = execute
        return self

    def __exit__(self, *_exc):
        import psycopg

        psycopg.Cursor.execute = self._original
        return False
