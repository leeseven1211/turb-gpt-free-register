"""固定 SQL 形态的测试观测；仅接收计数容器和领域参数。"""

from contextlib import contextmanager
from psycopg import Cursor
from unittest.mock import patch
from tests.storage_support.isolation import require_isolated


@contextmanager
def observe_observed(parent, request_account):
    require_isolated()
    execute = Cursor.execute

    def observed(cursor, query, *args, **kwargs):
        text = str(query)
        query_parameters = args[0] if args else ()
        selected_runs = query_parameters[0] if query_parameters else ()
        if (
            "operation_runs" in text
            and "FOR UPDATE" in text
            and isinstance(selected_runs, (list, tuple))
            and parent["last_run_id"] in selected_runs
        ):
            request_account.set()
        return execute(cursor, query, *args, **kwargs)

    with patch.object(Cursor, "execute", observed):
        yield
