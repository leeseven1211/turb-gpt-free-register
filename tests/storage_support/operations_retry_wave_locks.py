"""重试波次的独立数据库快照和旧单项锁竞争者。"""
from contextlib import contextmanager
from threading import Event, current_thread
import uuid
from unittest.mock import patch

from psycopg import Cursor
from psycopg.errors import DeadlockDetected, LockNotAvailable, QueryCanceled
from core.storage import records
from core.storage.operations import legacy_task_store, store
from tests.storage_support.isolation import require_isolated


def create_failed_mixed_targets():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        parent = store.create_runtime_task(task_type="account_completion", account_id=None,
            email="wave-parent@example.test", resource_family="completion_coordinator", conn=conn)
        child = store.create_runtime_task(task_type="wave_locks_native", account_id=1,
            email="wave-lock-1@example.test", parent_task_id=parent["id"], conn=conn)
        cur.execute(f"""INSERT INTO {legacy_task_store._table('account_action_tasks')}
            (task_uuid,task_type,account_id,email_snapshot,trigger,status,queued_at,result_summary)
            VALUES (%s,'plan_check',2,'wave-lock-2@example.test','manual','failed',now()::text,'{{}}')
            RETURNING id""", (uuid.uuid4().hex,))
        legacy_id = cur.fetchone()["id"]
        legacy = store.create_runtime_task(task_type="plan_check", account_id=2,
            email="wave-lock-2@example.test", source_system="account_action_tasks",
            source_id=str(legacy_id), conn=conn)
        cur.execute(f"UPDATE {store._table('operation_runs')} SET source_id=%s WHERE id=%s",
                    (str(legacy_id), legacy["run"]["id"]))
        cur.execute(f"UPDATE {store._table('operation_runs')} SET status='failed'")
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='failed'")
    return parent, child, legacy


def retry_facts_snapshot():
    """直接读取事实表，独立检查拒绝时全事务回滚。"""
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        facts = {}
        for table in ("operation_tasks", "operation_runs", "operation_events"):
            cur.execute(f"SELECT * FROM {store._table(table)} ORDER BY id")
            facts[table] = list(cur.fetchall())
        cur.execute(f"SELECT * FROM {records._qualified(records.ACCOUNTS)} ORDER BY id")
        facts["accounts"] = list(cur.fetchall())
        return facts


class RetryWaveLockRace:
    """旧入口先锁账号再请求父 Run；观测新波次是否反向持锁。"""
    def __init__(self, parent_run_id):
        require_isolated()
        self.parent_run_id = parent_run_id
        self.account_locked = Event()
        self.wave_parent_locked = Event()
        self.single_requests_parent = Event()
        self.database_lock_failures = []
        self.wave_lock_count = []

    def single_retry_order(self):
        require_isolated()
        with store._connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT id FROM {records._qualified(records.ACCOUNTS)} WHERE id=1 FOR UPDATE")
            self.account_locked.set()
            if not self.wave_parent_locked.wait(10):
                raise RuntimeError("批量波次未锁定父 Run")
            self.single_requests_parent.set()
            cur.execute(f"SELECT id FROM {store._table('operation_runs')} WHERE id=%s FOR UPDATE",
                        (self.parent_run_id,))
            return cur.fetchone()["id"]

    def unblock(self):
        self.wave_parent_locked.set()
        self.single_requests_parent.set()

    @contextmanager
    def observing(self):
        require_isolated()
        execute = Cursor.execute

        def observed(cursor, query, params=None, **kwargs):
            sql = str(query)
            try:
                result = execute(cursor, query, params, **kwargs)
            except (DeadlockDetected, LockNotAvailable, QueryCanceled) as exc:
                self.database_lock_failures.append(type(exc).__name__)
                raise
            if (not current_thread().name.startswith("single-retry")
                    and "operation_runs" in sql and "FOR UPDATE" in sql):
                self.wave_lock_count.append(True)
                self.wave_parent_locked.set()
                if not self.single_requests_parent.wait(10):
                    raise RuntimeError("旧单项未进入父 Run 竞争")
            return result

        with patch.object(Cursor, "execute", observed):
            yield
