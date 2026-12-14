"""邮箱密钥集合读取的隔离事务及游标观测。"""
from core.storage import records
from core.storage.email import secrets
from tests.storage_support.isolation import require_isolated


class _CursorCounter:
    def __init__(self, conn, queries):
        self.conn, self.queries = conn, queries

    def cursor(self, *args, **kwargs):
        return _CountingCursor(self.conn.cursor(*args, **kwargs), self.queries)

    def __getattr__(self, name):
        return getattr(self.conn, name)


class _CountingCursor:
    def __init__(self, cursor, queries):
        self.cursor, self.queries = cursor, queries

    def __enter__(self):
        self.cursor.__enter__()
        return self

    def __exit__(self, *args):
        return self.cursor.__exit__(*args)

    def execute(self, query, params=None, **kwargs):
        self.queries.append(str(query))
        return self.cursor.execute(query, params, **kwargs)

    def __getattr__(self, name):
        return getattr(self.cursor, name)


def copy_lines_with_query_observation(items):
    require_isolated()
    queries = []
    with records.transaction() as conn:
        result = secrets.read_many(items, 'copy_line', conn=_CursorCounter(conn, queries))
    return result, queries
