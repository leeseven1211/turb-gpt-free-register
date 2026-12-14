"""隔离 PostgreSQL 的语句观测，不向测试编排暴露游标。"""
from contextlib import contextmanager
import re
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


class AdmissionEventFailure:
    """保持跨两次受理调用的同一失败计数。"""
    def __init__(self):
        self.event_inserts = 0

    @contextmanager
    def patch(self):
        import json
        require_isolated()
        execute = Cursor.execute

        def fail_second_event(cursor, query, params=None, *args, **kwargs):
            text = str(query)
            if "INSERT INTO" in text and '"operation_events"' in text:
                self.event_inserts += 1
                bulk_values = json.loads(params[0]) if params and isinstance(params[0], str) and params[0].startswith("[") else []
                if len(bulk_values) > 1 or self.event_inserts == 2:
                    raise RuntimeError("synthetic event persistence failure")
            return execute(cursor, query, params, *args, **kwargs)

        with patch.object(Cursor, "execute", fail_second_event):
            yield


def operation_task_insert_count(statements):
    return sum("INSERT INTO" in text and "operation_tasks" in text for text in statements)


def fixed_table_insert_count(statements, table):
    if table not in {"operation_tasks", "operation_runs", "operation_events"}:
        raise ValueError("未知观测表")
    return sum('INSERT INTO' in text and f'"{table}"' in text for text in statements)


def account_select_count(statements):
    # ORM 按 PostgreSQL 标识符规则省略普通表名的引号，仍精确识别 FROM/JOIN 的目标表。
    account_table = re.compile(
        r'\b(?:FROM|JOIN)\s+(?:(?:"[^"]+"|[A-Za-z_]\w*)\.)?'
        r'(?:"registered_accounts"|registered_accounts)(?=\s|$)', re.IGNORECASE,
    )
    return sum(text.lstrip().upper().startswith("SELECT") and bool(account_table.search(text))
        for text in statements)
