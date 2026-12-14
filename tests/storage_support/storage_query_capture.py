"""独立 DBAPI 语句计数，保留调用时序与查询正文观测。"""


from tests.storage_support.isolation import require_isolated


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
