"""未启动回滚的固定内部SQL错误，保留原事务内已写Run证据。"""
from contextlib import contextmanager
from unittest.mock import patch
from psycopg.rows import dict_row
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated
from tests.storage_support.settlement_fault_matchers import targets


@contextmanager
def fail_after_run_update():
    require_isolated()
    original = common._connect
    observed = []
    class CursorProxy:
        def __init__(self, cursor, connection):
            self.cursor = cursor
            self.connection = connection
        def __getattr__(self, name):
            return getattr(self.cursor, name)
        def __enter__(self):
            self.cursor.__enter__()
            return self
        def __exit__(self, *args):
            return self.cursor.__exit__(*args)
        def execute(self, query, params=None, **kwargs):
            sql = " ".join(str(query).split())
            if not observed and targets(sql, "update", "operation_tasks"):
                # The prior native Run UPDATE is already visible inside
                # this transaction. Abort through a real PostgreSQL SQL
                # error before the Task projection can be applied.
                with self.connection.cursor(row_factory=dict_row) as probe:
                    probe.execute(f"SELECT status,execution_id FROM {common._table('operation_runs')}")
                    observed.extend(dict(row) for row in probe.fetchall())
                    probe.execute("SELECT 1 / 0")
                raise AssertionError("PostgreSQL division by zero did not fail")
            self.cursor.execute(query, params, **kwargs)
            return self
    class ConnectionProxy:
        def __init__(self, connection):
            self.connection = connection
        def __getattr__(self, name):
            return getattr(self.connection, name)
        def cursor(self, *args, **kwargs):
            return CursorProxy(self.connection.cursor(*args, **kwargs), self)
    @contextmanager
    def connect():
        with original() as connection:
            yield ConnectionProxy(connection)
    with patch.object(common, "_connect", side_effect=connect):
        yield observed
