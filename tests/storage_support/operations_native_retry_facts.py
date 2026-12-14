"""原生重跑测试的失败历史、独立读取和父认领锁竞争。"""
from contextlib import contextmanager
from threading import Event
from unittest.mock import patch

from psycopg import Cursor
from core.storage import records
from core.storage.operations import bulk_submission, store
from tests.storage_support.isolation import require_isolated


def create_failed_native_tasks(count=100, *, kind="center_test", source="native_operations", data=None):
    require_isolated()
    with store._connect() as conn:
        receipts = []
        for index in range(1, count + 1):
            task = store.create_runtime_task(task_type=kind, account_id=index,
                email=f"center-retry-{index}@example.test", source_system=source,
                source_id=f"{kind}:{index}", resource_family="openai_interactive", data=data or {}, conn=conn)
            receipts.append({"task_id": task["id"], "run_id": task["run"]["id"]})
        with conn.cursor() as cur:
            cur.execute(f"UPDATE {store._table('operation_runs')} SET status='failed',completed_at=now(),"
                        "data=data || '{\"remote_intent\":{\"kind\":\"remote_write\"},\"previous_only\":\"yes\"}'::jsonb")
            cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='failed',completed_at=now()")
    return receipts


def native_run_history():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT task_id,run_no,data FROM {store._table('operation_runs')} ORDER BY task_id,run_no")
        return list(cur.fetchall())


def reject_active_and_deactivated(active_task_id):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='running' WHERE id=%s", (active_task_id,))
        records.patch_row(records.ACCOUNTS, 3, changes={"account_status": "deactivated"}, conn=conn)


def prepare_parent_claim_race(parent, child):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        for task, status in ((child, "failed"), (parent, "queued")):
            cur.execute(f"UPDATE {store._table('operation_runs')} SET status=%s WHERE id=%s", (status, task["run"]["id"]))
            cur.execute(f"UPDATE {store._table('operation_tasks')} SET status=%s WHERE id=%s", (status, task["id"]))


class ParentClaimRace:
    def __init__(self, parent_run_id):
        self.parent_run_id = parent_run_id
        self.run_locked, self.retry_reached_account, self.release_claim = Event(), Event(), Event()

    @contextmanager
    def observing(self):
        require_isolated()
        execute = Cursor.execute

        def observed(cursor, query, params=None, **kwargs):
            text = str(query)
            result = execute(cursor, query, params, **kwargs)
            if ("operation_runs" in text and "status='queued'" in text and "FOR UPDATE" in text
                    and params == (self.parent_run_id,)):
                self.run_locked.set()
                if not self.release_claim.wait(10):
                    raise RuntimeError("父认领等待超时")
            if "registered_accounts" in text and "SELECT" in text and params == ([1],):
                self.retry_reached_account.set()
            return result

        with patch.object(Cursor, "execute", observed):
            yield


def create_cancel_tasks(specs):
    require_isolated()
    with store._connect() as conn:
        return bulk_submission.create_specs(specs, conn=conn)


def cancel_account_snapshots():
    require_isolated()
    return records.list_rows(records.ACCOUNTS)
