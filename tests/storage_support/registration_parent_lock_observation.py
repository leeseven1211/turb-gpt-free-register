"""注册后处理并发锁序的固定交错，不透出数据库回调。"""

from contextlib import contextmanager
from unittest.mock import patch

from psycopg import Cursor

from tests.storage_support.isolation import require_isolated


@contextmanager
def parent_lock_steps(context, first_run_locked, second_parent_checked, first_parent_checked, waits):
    require_isolated()
    execute = Cursor.execute

    def checked(key, event, message):
        waits[key] = event.wait(5)
        if not waits[key]:
            raise AssertionError(message)

    def observed(cursor, query, *args, **kwargs):
        text = str(query)
        parent_run = "operation_runs" in text and "WHERE id=ANY" in text and "FOR UPDATE SKIP LOCKED" in text
        parent_task = (
            "operation_tasks" in text
            and "WHERE id=ANY" in text
            and "FOR UPDATE SKIP LOCKED" in text
            and not getattr(context, "parent_checked", False)
        )
        if parent_run and context.role == "second":
            checked("second_run", first_run_locked, "first requester did not lock the parent Run")
        result = execute(cursor, query, *args, **kwargs)
        if parent_run and context.role == "first":
            first_run_locked.set()
            checked("first_task", second_parent_checked, "second requester did not check the parent Task")
        if parent_task:
            context.parent_checked = True
            if context.role == "second":
                second_parent_checked.set()
                checked("second_task", first_parent_checked, "first requester did not check the parent Task")
            else:
                first_parent_checked.set()
        return result

    with patch.object(Cursor, "execute", observed):
        yield
