"""隔离基准的 SQL 计数钩子。"""
from __future__ import annotations


def _query_counter():
    """统计采样窗口实际发出的 SQL 条数。"""
    import psycopg

    original = psycopg.Cursor.execute
    state = {"count": 0}

    def counting_execute(cursor, query, params=None, **kwargs):
        state["count"] += 1
        return original(cursor, query, params, **kwargs)

    psycopg.Cursor.execute = counting_execute
    return original, state


def _restore_query_counter(original) -> None:
    import psycopg

    psycopg.Cursor.execute = original


from contextlib import contextmanager


@contextmanager
def query_counter():
    """采样窗口只对外提供计数，原始驱动替换点留在存储层并总会恢复。"""
    original, state = _query_counter()
    try:
        yield state
    finally:
        _restore_query_counter(original)
