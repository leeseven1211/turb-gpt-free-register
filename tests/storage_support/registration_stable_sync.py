"""同批完整投影的隔离库观测点。"""
from contextlib import contextmanager
from threading import Lock
from unittest.mock import patch

from psycopg.rows import dict_row

from core.storage import postgres, records
from core.storage.operations import common, projection
from core.storage.registration import bulk_submission, projection_pending
from tests.storage_support.isolation import require_isolated


def create_jobs(count):
    require_isolated()
    jobs = bulk_submission.create_jobs(
        count=count, email_source='outlook', batch_id='stable-jobs', workers=3,
        config_snapshot={}, debug_enabled=False,
    )
    return [job['id'] for job in jobs]


def prepare(job_id, **changes):
    require_isolated()
    with records.transaction() as conn:
        records.patch_row(records.JOBS, job_id, changes, conn=conn)
        return projection_pending.enqueue(conn, 'job', job_id)


def requests():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        return conn.execute(f"""SELECT batch_id,task_id,job_id,source_version
            FROM {postgres.qualified('operation_projection_requests')} ORDER BY job_id,id""").fetchall()


def remove_anchor(batch_id):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"DELETE FROM {postgres.qualified('operation_projection_queue')} WHERE batch_id=%s", (batch_id,))


def queued_batches():
    require_isolated()
    with postgres.connect() as conn:
        return [row[0] for row in conn.execute(
            f"SELECT batch_id FROM {postgres.qualified('operation_projection_queue')} ORDER BY batch_id"
        )]


@contextmanager
def fail_after_refresh():
    from core.storage.operations import projection_requests

    require_isolated()
    request = projection_requests.request_refresh

    def fail(*args, **kwargs):
        request(*args, **kwargs)
        raise RuntimeError('模拟汇总请求写后中断')

    with patch.object(projection_requests, 'request_refresh', fail):
        yield


@contextmanager
def observe_sync():
    require_isolated()
    counters = {'transactions': 0, 'rollbacks': 0, 'queues': []}
    guard = Lock()
    original = common._connect
    lock = projection._lock_existing_projection_queue

    @contextmanager
    def connection():
        with guard:
            counters['transactions'] += 1
        with original() as conn:
            try:
                # 由数据库识别锁等待，线程超时仅防止测试进程挂住。
                conn.execute("SET LOCAL lock_timeout='1s'")
                yield conn
            except Exception:
                with guard:
                    counters['rollbacks'] += 1
                raise

    def observe(cur, batch_id):
        counters['queues'].append(batch_id)
        return lock(cur, batch_id)

    with patch.object(common, '_connect', connection), patch.object(projection, '_lock_existing_projection_queue', observe):
        yield counters
