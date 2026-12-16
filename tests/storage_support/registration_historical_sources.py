"""真实双连接在注册来源预判后切换当前原生执行。"""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import patch

from core.storage.operations import projection_registration_job as job_projection, store
from tests.storage_support import operations_projection_records as facts
from tests.storage_support.isolation import require_isolated


def project_while_selecting_native(job_id, task_id, native):
    require_isolated()
    checked, changed = Event(), Event()
    read = job_projection._current_task

    def pause_after_read(*args, **kwargs):
        result = read(*args, **kwargs)
        if not kwargs.get("lock") and not checked.is_set():
            checked.set()
            if not changed.wait(12):
                raise AssertionError("原生当前 Run 未及时提交")
        return result

    with patch.object(job_projection, "_current_task", pause_after_read), ThreadPoolExecutor(1) as pool:
        projection = pool.submit(store.sync_registration_job, job_id)
        try:
            if not checked.wait(12):
                raise AssertionError("注册同步未进入来源预判")
            facts.select_current_run(task_id, native, running=True)
            current = facts.projection_task(task_id)
        finally:
            changed.set()
        projection.result(timeout=12)
    return current
