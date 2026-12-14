"""历史重跑的语句计数、集合大小与精确事件写入故障。"""
from contextlib import contextmanager
import json
from unittest.mock import patch

from psycopg import Cursor
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated


@contextmanager
def count_statements():
    require_isolated()
    statements = []
    execute = Cursor.execute

    def measured(cursor, query, params=None, **kwargs):
        statements.append(True)
        return execute(cursor, query, params, **kwargs)

    with patch.object(Cursor, "execute", measured):
        yield statements


@contextmanager
def fail_event_write(*, number=1, message="isolated event failure"):
    require_isolated()
    events = []
    execute = Cursor.execute

    def broken(cursor, query, params=None, **kwargs):
        if str(query).lstrip().startswith(f"INSERT INTO {store._table('operation_events')}"):
            events.append(True)
            if len(events) == number:
                raise RuntimeError(message)
        return execute(cursor, query, params, **kwargs)

    with patch.object(Cursor, "execute", broken):
        yield events


@contextmanager
def recordset_payload_sizes():
    require_isolated()
    sizes = []
    execute = Cursor.execute

    def measured(cursor, query, params=None, **kwargs):
        if "jsonb_to_recordset" in str(query):
            for value in params or ():
                if isinstance(value, str) and value.startswith("["):
                    sizes.append(len(json.loads(value)))
        return execute(cursor, query, params, **kwargs)

    with patch.object(Cursor, "execute", measured):
        yield sizes
