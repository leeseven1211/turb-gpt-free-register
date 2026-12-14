"""注册补全父任务收口的固定事务、查询与命令。"""
from contextlib import contextmanager
from contextvars import ContextVar
from core.storage.operations import store
from core.storage.operations.bulk_retry_registration import reconcile_registration_many
from core.storage.operations.bulk_retry_projection import refresh_batches_many
from tests.storage_support.isolation import require_isolated

_active = ContextVar("registration_retry_fixture_connection", default=None)


@contextmanager
def scope():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        token = _active.set((conn, cur))
        try:
            yield
        finally:
            _active.reset(token)


def _handles():
    require_isolated()
    handles = _active.get()
    if handles is None:
        raise RuntimeError("注册补全夹具必须在所属事务内调用")
    return handles


def reconcile(*, child_task_ids=(), parent_run_ids=()):
    return reconcile_registration_many(_handles()[1], child_task_ids=child_task_ids, parent_run_ids=parent_run_ids)


def refresh_batches(batch_ids):
    return refresh_batches_many(_handles()[1], batch_ids)


def snapshot(run_id):
    cur = _handles()[1]
    cur.execute(f"""SELECT r.status,r.progress_stage,r.error_code,r.error_message,
        r.result_summary,r.completed_at,t.status AS task_status,t.current_stage,
        t.target_status,t.next_actions,t.last_run_id
        FROM {store._table('operation_runs')} r
        JOIN {store._table('operation_tasks')} t ON t.id=r.task_id WHERE r.id=%s""", (run_id,))
    return dict(cur.fetchone())


def projection_queue_rows():
    cur = _handles()[1]
    cur.execute(f"SELECT batch_id,status,reason FROM {store._table('operation_projection_queue')}")
    return list(cur.fetchall())


def completion_event_count(run_id=None):
    cur = _handles()[1]
    if run_id is None:
        cur.execute(f"SELECT count(*) AS n FROM {store._table('operation_events')} WHERE event_type='task.completion_updated'")
    else:
        cur.execute(f"SELECT count(*) AS n FROM {store._table('operation_events')} WHERE run_id=%s AND event_type='task.completion_updated'", (run_id,))
    return cur.fetchone()["n"]


def run_diagnostics(run_ids):
    cur = _handles()[1]
    cur.execute(f"SELECT id,diagnostic,diagnostic_revision FROM {store._table('operation_runs')} WHERE id=ANY(%s) ORDER BY id", (run_ids,))
    return cur.fetchall()


def queue_state(batch_id):
    cur = _handles()[1]
    cur.execute(f"SELECT * FROM {store._table('operation_projection_queue')} WHERE batch_id=%s", (batch_id,))
    return dict(cur.fetchone())


def batch_projection(batch_id):
    cur = _handles()[1]
    cur.execute(f"SELECT projection_status,projection_error,projection_next_retry_at FROM {store._table('operation_batches')} WHERE id=%s", (batch_id,))
    return dict(cur.fetchone())


def newer_run_state(run_id):
    cur = _handles()[1]
    cur.execute(f"SELECT data,status FROM {store._table('operation_runs')} WHERE id=%s", (run_id,))
    return dict(cur.fetchone())


def queue_count(batch_id):
    cur = _handles()[1]
    cur.execute(f"SELECT count(*) AS n FROM {store._table('operation_projection_queue')} WHERE batch_id=%s", (batch_id,))
    return cur.fetchone()["n"]


def waiting_parent_count(run_ids):
    cur = _handles()[1]
    cur.execute(f"SELECT count(*) AS n FROM {store._table('operation_runs')} WHERE id=ANY(%s) AND status='waiting'", (run_ids,))
    return cur.fetchone()["n"]
