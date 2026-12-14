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
