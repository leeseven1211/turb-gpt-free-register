"""固定 SQL 形态的测试观测；仅接收计数容器和领域参数。"""

from contextlib import contextmanager
from psycopg import Cursor
from unittest.mock import patch
from tests.storage_support.isolation import require_isolated
import threading


@contextmanager
def observe_measured(owner_thread, queries):
    require_isolated()
    execute = Cursor.execute

    def measured(cursor, query, *args, **kwargs):
        # 补丁覆盖整个进程，只统计当前同步调用的 SQL。
        if threading.get_ident() == owner_thread:
            queries.append(True)
        return execute(cursor, query, *args, **kwargs)

    with patch.object(Cursor, "execute", measured):
        yield
