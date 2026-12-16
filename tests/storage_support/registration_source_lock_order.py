"""真实运行时结算与注册投影反序取来源锁的隔离竞争。"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from threading import Event, get_ident
from unittest.mock import patch
from uuid import uuid4

from psycopg import Cursor

from core.storage import registration
from core.storage.operations import projection_registration_job, runtime, runtime_terminal, store
from tests.storage_support import operations_account_facts, operations_projection_records, record_fixtures
from tests.storage_support.operations_registration_facts import registration_chain_task_id
from tests.storage_support.isolation import require_isolated


def reverse_source_lock_race(*, emulate_old_order=False):
    require_isolated()
    operations_account_facts.initialize_records()
    registration.reset_ready()
    registration.init()
    store.reset_ready()
    store.init()
    root = record_fixtures.create_registration_job({
        'job_uuid': uuid4().hex, 'job_type': 'registration', 'status': 'running',
        'batch_id': uuid4().hex, 'email': 'source-lock-order@example.test',
        'created_at': '2026-12-01T00:00:00Z',
    })
    store.sync_registration_job(root)
    task_id = registration_chain_task_id(root)
    old_run = operations_projection_records.projection_task(task_id)['last_run_id']
    selected = record_fixtures.create_registration_job({
        'job_uuid': uuid4().hex, 'job_type': 'registration', 'status': 'stopped',
        'root_job_id': root, 'parent_job_id': root, 'retry_attempt': 1,
        'batch_id': uuid4().hex, 'email': 'source-lock-order@example.test',
        'created_at': '2026-12-01T00:00:01Z',
    })
    writer_ready, projection_at_task = Event(), Event()
    threads = {}
    sqlstates, errors = [], []
    terminal_event = runtime_terminal._insert_terminal_event
    lock_task = projection_registration_job._lock_current_task
    source = projection_registration_job._other_live_source
    execute = Cursor.execute

    def finish_event(*args, **kwargs):
        value = terminal_event(*args, **kwargs)
        if get_ident() == threads.get('runtime'):
            # finish_run 已持有 Run 和 Task，尚未进入父 Job 收口。
            writer_ready.set()
            if not projection_at_task.wait(15):
                raise TimeoutError('注册投影未到达 Task 取锁边界')
        return value

    def before_task(*args, **kwargs):
        if get_ident() == threads.get('projection'):
            projection_at_task.set()
        return lock_task(*args, **kwargs)

    def track(cursor, statement, *args, **kwargs):
        try:
            return execute(cursor, statement, *args, **kwargs)
        except Exception as exc:
            if get_ident() in threads.values() and getattr(exc, 'sqlstate', None):
                sqlstates.append(exc.sqlstate)
            raise

    def run(name, work):
        threads[name] = get_ident()
        try:
            work()
        except Exception as exc:
            errors.append(type(exc).__name__)

    # 仅审查复现实验启用旧取锁时机，不改主工作区源码。
    old_order = patch.object(projection_registration_job, '_other_live_source',
                             side_effect=lambda *args, **kwargs: source(*args, lock=True)) if emulate_old_order else nullcontext()
    with old_order, patch.object(runtime_terminal, '_insert_terminal_event', finish_event), \
            patch.object(projection_registration_job, '_lock_current_task', before_task), \
            patch.object(Cursor, 'execute', track), ThreadPoolExecutor(2) as pool:
        writer = pool.submit(run, 'runtime', lambda: runtime.finish_run(old_run, status='success'))
        try:
            if not writer_ready.wait(10):
                raise AssertionError('运行时未进入已持 Task 的结算边界')
            synced = pool.submit(run, 'projection', lambda: store.sync_registration_job(selected))
            synced.result(timeout=25)
        finally:
            projection_at_task.set()
        writer.result(timeout=25)
    current = operations_projection_records.projection_task(task_id)
    latest = operations_projection_records.projection_run(current['last_run_id'])
    return {'sqlstates': sqlstates, 'errors': errors, 'projection_reached_task': projection_at_task.is_set(),
            'status': current['status'], 'selected_source': latest['source_id'], 'selected_job': str(selected)}
