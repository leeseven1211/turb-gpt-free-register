"""Team 整次读取共享 PostgreSQL 只读可重复读快照。"""
from contextlib import contextmanager
from psycopg.rows import dict_row
from core.storage import postgres
from core.storage.task_query_context import task_query
from core.storage.teams.work_unit import _scope


@contextmanager
def read_snapshot():
    with task_query(), postgres.connect(row_factory=dict_row) as connection:
        connection.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
        with _scope(connection, read_only=True) as capability:
            yield capability
