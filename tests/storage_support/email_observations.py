"""邮箱集合读取与删除的独立 SQL 次数观测。"""
from contextlib import contextmanager
from unittest.mock import patch
from psycopg import Cursor
from tests.storage_support.isolation import require_isolated


class QueryObservations:
    def __init__(self):
        self.__queries = []

    def record(self, query):
        self.__queries.append(str(query))

    def __len__(self):
        return len(self.__queries)

    @property
    def has_for_update(self):
        return any('FOR UPDATE' in query.upper() for query in self.__queries)


@contextmanager
def queries():
    require_isolated()
    observations = QueryObservations()
    execute = Cursor.execute

    def measured(cursor, query, params=None, **kwargs):
        observations.record(query)
        return execute(cursor, query, params, **kwargs)

    with patch.object(Cursor, 'execute', measured):
        yield observations
