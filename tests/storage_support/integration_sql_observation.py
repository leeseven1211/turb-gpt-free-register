"""隔离 PostgreSQL 的语句观测，不向测试编排暴露游标。"""
from contextlib import contextmanager
from unittest.mock import patch

from psycopg import Cursor
from tests.storage_support.isolation import require_isolated


@contextmanager
def capture(statements):
    require_isolated()
    execute = Cursor.execute

    def observe(cursor, query, *args, **kwargs):
        statements.append(str(query))
        return execute(cursor, query, *args, **kwargs)

    with patch.object(Cursor, "execute", observe):
        yield


@contextmanager
def capture_codex_reads(statements):
    require_isolated()
    execute = Cursor.execute

    def observe(cursor, query, *args, **kwargs):
        text = str(query)
        if text.lstrip().upper().startswith("SELECT") and "codex_credentials" in text:
            statements.append(text)
        return execute(cursor, query, *args, **kwargs)

    with patch.object(Cursor, "execute", observe):
        yield


@contextmanager
def capture_task_connections(statements, connections):
    require_isolated()
    execute = Cursor.execute

    def observe(cursor, query, *args, **kwargs):
        text = str(query)
        statements.append(text)
        if 'INSERT INTO' in text and '"operation_tasks"' in text:
            connections.add(id(cursor.connection))
        return execute(cursor, query, *args, **kwargs)

    with patch.object(Cursor, "execute", observe):
        yield
