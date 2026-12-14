"""结算清理使用的离线数据库替身，只导出调用事实。"""

from contextlib import contextmanager
from unittest.mock import Mock, patch
from core.storage import postgres, records


class CleanupObservation:
    def __init__(self, cursor, connect, initialize):
        self._cursor = cursor
        self._connect = connect
        self._initialize = initialize

    @property
    def executions(self):
        return [call.args for call in self._cursor.execute.call_args_list]

    @property
    def connect_calls(self):
        return self._connect.call_count

    @property
    def initialization_calls(self):
        return self._initialize.call_count

    @property
    def deadline(self):
        return self._connect.call_args.kwargs["deadline"]


@contextmanager
def cleanup_snapshot(rows, *, drift=False, domain=None):
    from contextlib import ExitStack
    from core.storage.operations.common import settlement_scope

    cursor = Mock()
    cursor.__enter__ = Mock(return_value=cursor)
    cursor.__exit__ = Mock(return_value=False)
    if isinstance(rows, list):
        cursor.fetchone.side_effect = rows
    else:
        cursor.fetchone.return_value = rows
    cursor.rowcount = 1
    connection = Mock()
    connection.__enter__ = Mock(return_value=connection)
    connection.__exit__ = Mock(return_value=False)
    connection.cursor.return_value = cursor
    with ExitStack() as stack:
        from tests.storage_support.orm_cleanup import cleanup_orm_sessions
        stack.enter_context(cleanup_orm_sessions(cursor))
        connect = stack.enter_context(patch.object(postgres, "connect", return_value=connection))
        if drift:
            stack.enter_context(patch.object(records, "_READY_KEY", "different-database-schema"))
        initialize = stack.enter_context(
            patch.object(records, "init", side_effect=AssertionError("cleanup attempted DDL"))
        )
        if domain is not None:
            stack.enter_context(settlement_scope(domain, deadline=123.0))
        yield CleanupObservation(cursor, connect, initialize)
