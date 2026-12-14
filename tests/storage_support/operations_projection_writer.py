"""投影恢复回归的真实写者行锁与阻塞方诊断。"""
from contextlib import contextmanager
from unittest.mock import patch
import time
import uuid
from threading import Event
from psycopg.rows import dict_row
from core.storage import postgres as pg
from core.storage.operations import projection
from tests.storage_support.isolation import require_isolated


def mark_projection_task_running(task_id):
    require_isolated()
    with pg.connect() as conn:
        conn.execute(f"UPDATE {pg.qualified('operation_tasks')} SET status='running' WHERE id=%s", (task_id,))


def repair_task_projection(batch_id, started, state):
    require_isolated()
    with pg.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute("SET LOCAL statement_timeout='5s'")
        state['pid'] = conn.info.backend_pid
        started.set()
        return projection._repair_terminal_task_projection(cur, batch_id)


class ProjectionWriter:
    def __init__(self, writer):
        self.__writer = writer

    def create_late_running_run(self, fixture):
        token = uuid.uuid4().hex
        new_run = self.__writer.execute(f"INSERT INTO {pg.qualified('operation_runs')} "
            "(run_uuid,task_id,run_no,source_system,source_id,batch_id,status) "
            "VALUES (%s,%s,2,'projection_recovery_late',%s,%s,'running') RETURNING id",
            (token, fixture['task'], token, fixture['batch'])).fetchone()['id']
        self.__writer.execute(f"UPDATE {pg.qualified('operation_tasks')} SET status='running',last_run_id=%s WHERE id=%s",
                              (new_run, fixture['task']))
        return new_run

    def observe_blocked_repair(self, worker_pid):
        deadline = time.monotonic() + 2
        blocked = False
        with pg.connect(row_factory=dict_row) as observer:
            while time.monotonic() < deadline:
                blocked = observer.execute('SELECT %s=ANY(pg_blocking_pids(%s)) AS blocked',
                                           (self.__writer.info.backend_pid, worker_pid)).fetchone()['blocked']
                if blocked:
                    break
                Event().wait(0.01)
        return blocked

    def publish_new_run(self):
        self.__writer.commit()

    def close(self):
        self.__writer = None


@contextmanager
def projection_writer_scope():
    require_isolated()
    with pg.connect(row_factory=dict_row) as conn:
        writer = ProjectionWriter(conn)
        try:
            yield writer
        finally:
            writer.close()


@contextmanager
def fail_after_projection_stage(stage):
    """真实阶段 SQL 完成后抛错，保持原阶段事务回滚边界。"""
    require_isolated()
    name = {"events": "_project_registration_fact_events", "refresh": "_refresh_batches"}[stage]
    original = getattr(projection, name)
    def failed(*args, **kwargs):
        original(*args, **kwargs)
        raise RuntimeError(f"合成{stage}阶段故障")
    with patch.object(projection, name, failed):
        yield


@contextmanager
def before_projection_events(callback):
    """回调只接收阶段通知；原游标始终留在本夹具。"""
    require_isolated()
    original = projection._project_registration_fact_events
    def observed(cursor, batch_id):
        callback()
        return original(cursor, batch_id)
    with patch.object(projection, "_project_registration_fact_events", observed):
        yield
