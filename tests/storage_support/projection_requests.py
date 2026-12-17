"""隔离 PostgreSQL 的同批汇总投递、行版本和竞争观测。"""
from contextlib import contextmanager
from unittest.mock import patch

from core.storage.operations import common, projection_queue, projection_requests
from tests.storage_support.isolation import require_isolated


def append(batch, task, *versions):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        for version in versions:
            projection_requests.request_refresh(cur, batch_id=batch, task_id=task, job_id=task, source_version=version)


def merge(*, interrupt=False, concurrent=None):
    require_isolated()
    enqueue = projection_queue._enqueue_batch_projection_cur

    def observe(*args, **kwargs):
        result = enqueue(*args, **kwargs)
        if concurrent:
            append(*concurrent)
        return result

    with common._connect() as conn, conn.cursor() as cur:
        cur.execute("SET LOCAL statement_timeout='2s'")
        with patch.object(projection_queue, '_enqueue_batch_projection_cur', observe):
            count = projection_requests.merge_requests(cur)
        if interrupt:
            raise RuntimeError('模拟提交前中断')
        return count


def snapshot(batch):
    require_isolated()
    with common._connect() as conn:
        return conn.execute(f"""SELECT count(*) AS total,min(requested_at) AS first,max(source_version) AS newest
            FROM {common._table('operation_projection_requests')} WHERE batch_id=%s""", (batch,)).fetchone()


@contextmanager
def busy_queue(batch):
    require_isolated()
    with common._connect() as conn:
        conn.execute(f"SELECT id FROM {common._table('operation_projection_queue')} WHERE batch_id=%s FOR UPDATE",
                     (batch,))
        yield


def versions(task):
    require_isolated()
    with common._connect() as conn:
        return conn.execute(f"""
            SELECT t.xmin::text AS task, r.xmin::text AS run, a.xmin::text AS attempt, b.xmin::text AS batch
            FROM {common._table('operation_tasks')} t
            JOIN {common._table('operation_runs')} r ON r.id=t.last_run_id
            JOIN {common._table('registration_attempts')} a ON a.id=t.attempt_id
            JOIN {common._table('operation_batches')} b ON b.id=t.batch_id
            WHERE t.id=%s""", (task,)).fetchone()


@contextmanager
def uncommitted_request(batch, task, version):
    """先分配请求 ID，待另一连接完成多轮合并后再提交。"""
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        projection_requests.request_refresh(cur, batch_id=batch, task_id=task, job_id=task, source_version=version)
        yield
