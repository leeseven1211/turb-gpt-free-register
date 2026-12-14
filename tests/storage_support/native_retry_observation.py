"""原生重跑 SQL 的有限计数、记录集大小与固定故障观测。"""
from contextlib import contextmanager
from dataclasses import dataclass, field
import json
import threading
from unittest.mock import patch
from psycopg import Cursor
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated


@dataclass
class RetryMeasurements:
    statement_count: int = 0
    has_savepoint: bool = False
    payload_sizes: list[int] = field(default_factory=list)


@contextmanager
def measure(*, current_thread_only=False):
    require_isolated()
    observed = RetryMeasurements()
    original = Cursor.execute
    owner_thread = threading.get_ident()

    def measured(cursor, query, params=None, **kwargs):
        if current_thread_only and threading.get_ident() != owner_thread:
            return original(cursor, query, params, **kwargs)
        statement = str(query)
        observed.statement_count += 1
        observed.has_savepoint |= "SAVEPOINT" in statement
        if "jsonb_to_recordset" in statement:
            for parameter in params or ():
                if isinstance(parameter, str) and parameter.startswith("["):
                    observed.payload_sizes.append(len(json.loads(parameter)))
        return original(cursor, query, params, **kwargs)

    with patch.object(Cursor, "execute", measured):
        yield observed


@contextmanager
def signal_latest_attempt_read(task_locked):
    require_isolated()
    original = Cursor.execute

    def observed(cursor, query, params=None, **kwargs):
        if "SELECT DISTINCT ON (task_id)" in str(query):
            task_locked.set()
        return original(cursor, query, params, **kwargs)

    with patch.object(Cursor, "execute", observed):
        yield


@contextmanager
def fail_queued_event():
    require_isolated()
    original = Cursor.execute

    def fail(cursor, query, params=None, **kwargs):
        if str(query).lstrip().startswith(f"INSERT INTO {store._table('operation_events')}"):
            raise RuntimeError("isolated event failure")
        return original(cursor, query, params, **kwargs)

    with patch.object(Cursor, "execute", fail):
        yield
