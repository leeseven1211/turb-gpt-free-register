"""事实消费的来源锁、租约易主与升级对账隔离夹具。"""
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from threading import Event, get_ident
import time
from unittest.mock import patch
from uuid import uuid4

from psycopg.rows import dict_row

from core.storage import postgres as pg, registration
from core.storage.operations import projection, projection_events, projection_replay, store
from core.storage.registration import projection_pending
from tests.storage_support import operations_account_facts, operations_projection_records as records
from tests.storage_support import registration_pending_queue as queue
from tests.storage_support.isolation import require_isolated

STAMP = datetime(2026, 10, 15, 12, tzinfo=timezone.utc)


def initialize():
    require_isolated()
    operations_account_facts.initialize_records()
    registration.reset_ready()
    registration.init()
    store.reset_ready()
    store.init()


@dataclass
class Fixture:
    batch: int
    job: int
    attempt: int
    token: str
    fact: int
    task: int | None = None
    run: int | None = None

    def add_task(self):
        token = uuid4().hex
        self.task = records.create_projection_task(dict(
            task_uuid=token, source_system='replay_fencing', source_id=token, batch_id=self.batch,
            attempt_id=self.attempt, task_type='registration', target_type='synthetic',
            requested_action='registration', status='failed',
        ))
        return self.task

    def add_run(self):
        self.run = records.create_projection_run(dict(
            run_uuid=uuid4().hex, task_id=self.task, run_no=1, source_system='registration_jobs',
            source_id=str(self.job), batch_id=self.batch, status='failed',
        ))
        records.select_current_run(self.task, self.run)
        return self.run


def fixture(*, task=True, run=True):
    require_isolated()
    token = uuid4().hex
    batch = records.create_projection_batch(dict(
        batch_uuid=token, source_system='registration_batches', source_id=token,
        batch_type='registration', title='合成事实对账', status='failed',
    ))
    job = records.create_source_job(dict(
        job_uuid=token, email=f'{token}@example.test', created_at=STAMP, updated_at=STAMP,
        status='failed', batch_id=token, data={},
    ))
    attempt = records.create_source_attempt(dict(
        attempt_uuid=token, root_job_id=job, source_root_job_id=job,
        email_snapshot=f'{token}@example.test', checkpoint='created',
    ))
    records.bind_job_attempt(job, attempt)
    fact = records.create_source_event(dict(
        event_uuid=token, attempt_id=attempt, job_id=job, created_at=STAMP,
        checkpoint='created', event_type='synthetic.checkpoint', message='已保存事实', detail={},
    ))
    result = Fixture(batch, job, attempt, token, fact)
    if task:
        result.add_task()
        if run:
            result.add_run()
    return result


def consume_batch(item):
    require_isolated()
    projection.enqueue_batch_projection(item.batch, reason='registration_job_updated')
    return projection.run_projection_once(worker_id='replay-fencing')


def marker(item):
    return bool((records.projection_batch(item.batch)['data'] or {}).get('registration_facts_reconciled_v3'))


def projected(item):
    return next((row for row in records.projected_events(xmin=True) if row['source_id'] == item.token), None)


def pending():
    return queue.pending()


def upgrade_from_v2():
    queue.as_v2()
    registration.reset_ready()


def make_available():
    require_isolated()
    with pg.connect() as conn:
        conn.execute(f'UPDATE {pg.qualified("registration_projection_pending")} SET available_at=now()')


def replay_once():
    return projection_replay.replay_once()


@contextmanager
def forbid_full_reconcile():
    with patch.object(projection, '_project_registration_fact_events', side_effect=AssertionError('重复全量核对')):
        yield


class ExpiredConsumer:
    """领取后暂停旧消费者，新消费者完成后再注入旧计算结果。"""
    def __init__(self, item):
        require_isolated()
        with pg.connect() as conn:
            self.pending_id = projection_pending.enqueue(conn, 'fact', item.fact)
        self.old = projection_pending.claim()
        self.waiting, self.resume = Event(), Event()
        self.thread = None

    @contextmanager
    def observing(self):
        project = projection_events.fact_projection_jobs
        write = projection_events.write_events

        def paused(cur, ids):
            if get_ident() == self.thread:
                self.waiting.set()
                if not self.resume.wait(15):
                    raise TimeoutError('旧消费者未恢复')
            return project(cur, ids)

        def stale(cur, values):
            if get_ident() == self.thread:
                values = [dict(row, message='旧消费者计算结果', run_id=None) for row in values]
            return write(cur, values)

        with patch.object(projection_events, 'fact_projection_jobs', paused), patch.object(projection_events, 'write_events', stale):
            yield

    def old_consumer(self):
        self.thread = get_ident()
        done = projection_replay._project_sources(self.old)
        projection_pending.settle(self.old, done)
        return done

    def replacement(self):
        queue.expire(self.pending_id)
        rows = projection_pending.claim()
        done = projection_replay._project_sources(rows)
        projection_pending.settle(rows, done)
        return rows, done


class FactLockRace:
    """全量持事实锁时，增量须等待后重读映射，主线程只观测不等待其完成。"""
    def __init__(self, item):
        self.item = item
        self.waiting, self.resume, self.incremental_started = Event(), Event(), Event()
        self.full_thread = None
        self.full_pid = self.incremental_pid = None

    @contextmanager
    def observing(self):
        write = projection_events.write_events

        def paused(cur, values):
            if get_ident() == self.full_thread:
                self.full_pid = cur.connection.info.backend_pid
                self.waiting.set()
                if not self.resume.wait(15):
                    raise TimeoutError('全量投影未恢复')
            return write(cur, values)

        with patch.object(projection_events, 'write_events', paused):
            yield

    def full(self):
        require_isolated()
        self.full_thread = get_ident()
        with pg.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
            return projection_events._project_registration_fact_events(cur, self.item.batch)

    def incremental(self):
        require_isolated()
        with pg.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
            self.incremental_pid = conn.info.backend_pid
            self.incremental_started.set()
            return projection_events.project_fact_ids(cur, [self.item.fact])

    def blocked_by_fact_owner(self):
        require_isolated()
        if not self.incremental_started.wait(5):
            return False
        deadline = time.monotonic() + 3
        with pg.connect() as observer:
            while time.monotonic() < deadline:
                if observer.execute('SELECT %s=ANY(pg_blocking_pids(%s))',
                                    (self.full_pid, self.incremental_pid)).fetchone()[0]:
                    return True
                time.sleep(0.01)
        return False
