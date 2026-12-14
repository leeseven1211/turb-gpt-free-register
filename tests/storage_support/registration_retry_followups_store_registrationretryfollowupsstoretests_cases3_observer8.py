"""固定 SQL 形态的测试观测；仅接收计数容器和领域参数。"""

from contextlib import contextmanager
from psycopg import Cursor
from unittest.mock import patch
from tests.storage_support.isolation import require_isolated
import json


@contextmanager
def observe_measured(sizes):
    require_isolated()
    execute = Cursor.execute

    def measured(cursor, query, *args, **kwargs):
        if "jsonb_to_recordset" in str(query) and str(query).lstrip().startswith(("INSERT", "UPDATE")):
            parameters = args[0] if args else ()
            sizes.extend(
                len(value)
                for value in (
                    json.loads(parameter)
                    for parameter in parameters
                    if isinstance(parameter, str) and parameter.startswith("[")
                )
                if isinstance(value, list)
            )
        return execute(cursor, query, *args, **kwargs)

    with patch.object(Cursor, "execute", measured):
        yield
