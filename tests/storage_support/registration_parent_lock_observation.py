"""注册后处理并发锁序的固定交错，不透出数据库回调。"""

from contextlib import contextmanager
from unittest.mock import patch

from core.storage.orm import closing_job_access

from tests.storage_support.isolation import require_isolated


@contextmanager
def parent_lock_steps(context, first_run_locked, second_parent_checked, first_parent_checked, waits):
    require_isolated()
    execute = closing_job_access.operation

    def checked(key, event, message):
        waits[key] = event.wait(5)
        if not waits[key]:
            raise AssertionError(message)

    def observed(cursor, statement):
        lock = statement._for_update_arg
        tables = {table.name for table in statement.get_final_froms()}
        skip_locked = lock is not None and lock.skip_locked
        parent_run = "operation_runs" in tables and skip_locked
        parent_task = (
            "operation_tasks" in tables
            and skip_locked
            and not getattr(context, "parent_checked", False)
        )
        if parent_run and context.role == "second":
            checked("second_run", first_run_locked, "first requester did not lock the parent Run")
        result = execute(cursor, statement)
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

    with patch.object(closing_job_access, "operation", observed):
        yield
