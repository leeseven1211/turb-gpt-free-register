"""注册补跑收口的独立数据库事实与批次锁竞争。"""
from contextlib import contextmanager
from threading import Event
from unittest.mock import patch

from core.storage import postgres
from core.storage.operations import store as operation
from tests.storage_support.isolation import require_isolated


def persisted_task_run(task_id, run_id):
    require_isolated()
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id,status,last_run_id,batch_id,error_message "
                    f"FROM {operation._table('operation_tasks')} WHERE id=%s", (int(task_id),))
        task = dict(cur.fetchone())
        cur.execute(f"SELECT id,task_id,status,error_message FROM {operation._table('operation_runs')} WHERE id=%s",
                    (int(run_id),))
        return task, dict(cur.fetchone())


@contextmanager
def legacy_closeout_search_path():
    schema = require_isolated()
    real_connect = postgres.connect

    @contextmanager
    def schema_connection(*args, **kwargs):
        with real_connect(*args, **kwargs) as conn, conn.cursor() as cur:
            cur.execute(f"SET search_path TO {postgres.quote_identifier(schema)}")
            yield conn

    with patch.object(postgres, "connect", side_effect=schema_connection):
        yield


def mark_parent_terminal(parent_id, parent_run_id, terminal_status):
    require_isolated()
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {operation._table('operation_runs')} SET status=%s,completed_at=now(),"
                    "progress_stage='complete',error_message=%s WHERE id=%s",
                    (terminal_status, f"父协调 Run 已{terminal_status}", parent_run_id))
        cur.execute(f"UPDATE {operation._table('operation_tasks')} SET status=%s,current_stage='complete',"
                    "completed_at=now(),error_message=%s WHERE id=%s",
                    (terminal_status, f"父协调 Task 已{terminal_status}", parent_id))


def reconcile_child(queued):
    require_isolated()
    from core.storage.operations import registration_completion
    with operation._connect() as conn, conn.cursor() as cur:
        return registration_completion.reconcile_parent_registration_job_for_child(
            cur, queued["task_id"], child_run_id=queued["run_id"])


class ParentBatchLock:
    def __init__(self, batch_id, kind):
        require_isolated()
        if kind not in {"row", "advisory"}:
            raise ValueError("未知父批次锁类型")
        self.batch_id, self.kind = batch_id, kind
        self.locked, self.release = Event(), Event()

    def hold(self):
        require_isolated()
        with operation._connect() as conn, conn.cursor() as cur:
            if self.kind == "row":
                cur.execute(f"SELECT id FROM {operation._table('operation_batches')} WHERE id=%s FOR UPDATE", (self.batch_id,))
            else:
                cur.execute("SELECT pg_advisory_xact_lock(%s)", (self.batch_id,))
            self.locked.set()
            if not self.release.wait(5):
                raise RuntimeError("锁释放事件超时")
