"""账号语句与连接计数的有限动态适配器，不返回驱动或原始执行函数。"""
from contextlib import contextmanager
from types import MethodType

from psycopg import Cursor
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


class StatementTrace:
    def __init__(self, on_statement=None):
        self._original = Cursor.execute
        self._on_statement = on_statement

    def __get__(self, instance, _owner):
        return self if instance is None else MethodType(self, instance)

    def __call__(self, cursor, query, *args, **kwargs):
        require_isolated()
        if self._on_statement is not None:
            self._on_statement(str(query))
        return self._original(cursor, query, *args, **kwargs)


class ConnectionTrace:
    def __init__(self):
        self._original = postgres.connect

    def __call__(self, *args, **kwargs):
        require_isolated()
        return self._original(*args, **kwargs)


@contextmanager
def task_query_scope():
    from core.storage.task_query_context import task_query

    require_isolated()
    with task_query():
        yield
