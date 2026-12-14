"""取消扫描与延迟解锁 Job 的固定竞争边界。"""

from threading import Event
from unittest.mock import patch
from psycopg import Cursor
from core.storage import records, sub2api, sub2api_monitor
from core.storage.operations import store as operations
from tests.storage_support.isolation import require_isolated


class CancelSweepRace:
    def __init__(self, job_id, task, status, run_status):
        require_isolated()
        self.job_id = job_id
        self.locked, self.release, self.unlocked = Event(), Event(), Event()
        with records.transaction() as conn, conn.cursor() as cur:
            cur.execute(
                f"UPDATE {operations._table('operation_runs')} SET status=%s WHERE id=%s",
                (run_status, task["run"]["id"]),
            )
            cur.execute(
                f"UPDATE {operations._table('operation_tasks')} SET status=%s WHERE id=%s",
                (run_status, task["id"]),
            )
            cur.execute(
                f"UPDATE {sub2api._table()} SET status=%s,run_id=%s WHERE id=%s",
                (status, task["run"]["id"], job_id),
            )

    def hold_job(self):
        require_isolated()
        try:
            with records.transaction() as conn, conn.cursor() as cur:
                cur.execute(
                    f"SELECT id FROM {sub2api._table()} WHERE id=%s FOR UPDATE", (self.job_id,)
                )
                self.locked.set()
                if not self.release.wait(timeout=5):
                    raise AssertionError("cancel sweep did not finish")
        finally:
            self.unlocked.set()

    def enqueue_after_cancel(self):
        require_isolated()
        execute = Cursor.execute

        def release_after_cancel(cursor, query, *args, **kwargs):
            result = execute(cursor, query, *args, **kwargs)
            if "SET status='cancelled'" in str(query):
                self.release.set()
                if not self.unlocked.wait(timeout=5):
                    raise AssertionError("job lock was not released")
            return result

        with patch.object(Cursor, "execute", release_after_cancel), records.transaction() as conn:
            return sub2api_monitor.enqueue_due_many(
                "frozen-backend", include_retries=True, conn=conn
            )
