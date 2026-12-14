"""账号语句与连接计数的有限动态适配器，不返回驱动或原始执行函数。"""
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import patch

from psycopg import Cursor
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


@contextmanager
def observe_statements(on_statement=None):
    """仅发送 SQL 文本和值计数；执行函数与游标不离开支持层。"""
    require_isolated()
    observed = SimpleNamespace(call_count=0)
    original = Cursor.execute
    def execute(cursor, query, *args, **kwargs):
        observed.call_count += 1
        if on_statement is not None:
            on_statement(str(query))
        return original(cursor, query, *args, **kwargs)
    with patch.object(Cursor, "execute", execute):
        yield observed


@contextmanager
def count_connections():
    """记录固定连接入口调用次数，连接仅供被测存储层使用。"""
    require_isolated()
    observed = SimpleNamespace(call_count=0)
    original = postgres.connect
    def connected(*args, **kwargs):
        observed.call_count += 1
        return original(*args, **kwargs)
    with patch.object(postgres, "connect", connected):
        yield observed


@contextmanager
def task_query_scope():
    from core.storage.task_query_context import task_query

    require_isolated()
    with task_query():
        yield
