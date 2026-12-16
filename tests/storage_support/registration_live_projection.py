"""注册投影并发与补偿验收的隔离库观察点。"""
from contextlib import contextmanager
from unittest.mock import patch

from psycopg.rows import dict_row

from core.storage import postgres as pg
from tests.storage_support.isolation import require_isolated


@contextmanager
def block_shared_row(kind, batch):
    require_isolated()
    table = pg.qualified("operation_projection_queue" if kind == "queue" else "operation_batches")
    column = "batch_id" if kind == "queue" else "id"
    with pg.connect() as conn:
        assert conn.execute(f"SELECT id FROM {table} WHERE {column}=%s FOR UPDATE", (batch,)).fetchone()
        yield


def current(job_id):
    require_isolated()
    with pg.connect(row_factory=dict_row) as conn:
        return conn.execute(
            f"""SELECT t.id,t.status,t.batch_id,t.current_stage,r.progress_stage,r.status AS run_status,
                       r.progress_steps,r.data->>'route_attempt_no' AS route
                FROM {pg.qualified('operation_tasks')} t
                JOIN {pg.qualified('operation_runs')} r ON r.id=t.last_run_id
                WHERE r.source_system='registration_jobs' AND r.source_id=%s""", (str(job_id),),
        ).fetchone()


def make_available():
    require_isolated()
    with pg.connect() as conn:
        return conn.execute(
            f"UPDATE {pg.qualified('registration_projection_pending')} SET available_at=now()"
        ).rowcount


def pending_count():
    require_isolated()
    with pg.connect() as conn:
        return conn.execute(f"SELECT count(*) FROM {pg.qualified('registration_projection_pending')}").fetchone()[0]


def pending_rows():
    require_isolated()
    with pg.connect(row_factory=dict_row) as conn:
        return conn.execute(
            f"SELECT id,kind,source_id,generation,attempts,leased_until "
            f"FROM {pg.qualified('registration_projection_pending')} ORDER BY id"
        ).fetchall()


def expire_pending_leases():
    require_isolated()
    with pg.connect() as conn:
        conn.execute(f"UPDATE {pg.qualified('registration_projection_pending')} "
                     "SET leased_until=now()-interval '1 second', available_at=now()")


def replay_once():
    from core.storage.operations.projection_replay import replay_once as replay

    require_isolated()
    return replay()


@contextmanager
def before_queue_lock(callback):
    from core.storage.operations import projection

    require_isolated()
    original = projection._lock_existing_projection_queue

    def observed(*args, **kwargs):
        callback()
        return original(*args, **kwargs)

    with patch.object(projection, "_lock_existing_projection_queue", observed):
        yield


@contextmanager
def fail_replay_settle():
    from core.storage.registration import projection_pending

    require_isolated()
    with patch.object(projection_pending, "settle", side_effect=RuntimeError("合成确认前退出")):
        yield
