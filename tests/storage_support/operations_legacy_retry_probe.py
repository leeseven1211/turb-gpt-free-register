"""历史重跑的语句计数、集合大小与精确事件写入故障。"""
from contextlib import contextmanager
import json
from unittest.mock import patch

from psycopg import Cursor
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated
from tests.storage_support.operations_cancellation_work import _payload_sizes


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
        if str(query).lstrip().replace('"', '').startswith(f"INSERT INTO {store._table('operation_events')}".replace('"', '')):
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
            sizes.extend(_payload_sizes(params))
        return execute(cursor, query, params, **kwargs)

    with patch.object(Cursor, "execute", measured):
        yield sizes


@contextmanager
def fail_credential_marker_write():
    require_isolated()
    from core.storage import records
    execute = Cursor.execute

    def fail_marker(cursor, query, params=None, **kwargs):
        if str(query).lstrip().replace('"', '').startswith(f"UPDATE {records._qualified(records.CODEX_CREDENTIALS)}".replace('"', '')):
            raise RuntimeError("isolated marker failure")
        return execute(cursor, query, params, **kwargs)

    with patch.object(Cursor, "execute", fail_marker):
        yield
