"""原生重试回归的精确锁阶段观测和竞争写入。"""
from contextlib import contextmanager
from threading import current_thread
from unittest.mock import patch
from psycopg import Cursor
from core.storage import records
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated


@contextmanager
def observe_retry_locks(stage, *, reached=None, proceed=None, seen=None):
    require_isolated()
    if stage not in {'latest', 'worker_parent', 'accounts', 'parent_runs', 'replace_parent', 'child_parent'}:
        raise ValueError('未知重试锁观察阶段')
    execute = Cursor.execute

    def observed(cursor, query, params=None, **kwargs):
        sql = str(query)
        worker = current_thread().name.startswith('retry-worker')
        if stage == 'latest' and 'SELECT DISTINCT ON (task_id)' in sql:
            reached.set()
        if stage == 'worker_parent':
            if worker and f"UPDATE {store._table('operation_tasks')}" in sql:
                reached.set()
                if not proceed.wait(10):
                    raise RuntimeError('测试未达到父 Run 锁')
            if not worker and 'operation_runs' in sql and 'FOR UPDATE' in sql:
                proceed.set()
        if stage in {'parent_runs', 'replace_parent'} and 'operation_runs' in sql and 'FOR UPDATE' in sql:
            if stage != 'replace_parent' or not seen:
                if seen is not None:
                    seen.append(True)
                reached.set()
                if stage == 'replace_parent' and not proceed.wait(10):
                    raise RuntimeError('测试父代次未完成切换')
        result = execute(cursor, query, params, **kwargs)
        if stage == 'accounts' and records._qualified(records.ACCOUNTS) in sql and 'ANY' in sql and 'FOR UPDATE' in sql:
            reached.set()
        if stage == 'child_parent' and 'operation_runs' in sql and 'FOR UPDATE' in sql:
            reached.set()
        return result

    with patch.object(Cursor, 'execute', observed):
        yield


@contextmanager
def change_task_identity_before_lock(task_id, *, new_parent=None):
    require_isolated()
    changed = []
    execute = Cursor.execute

    def transfer(cursor, query, params=None, **kwargs):
        if not changed and str(query).startswith(
                f"SELECT * FROM {store._table('operation_tasks')} WHERE id=ANY(%s) ORDER BY id FOR UPDATE"):
            changed.append(True)
            with store._connect() as other, other.cursor() as writer:
                if new_parent is None:
                    execute(writer, f"UPDATE {store._table('operation_tasks')} SET account_id=2 WHERE id=%s", (task_id,))
                else:
                    execute(writer, f"UPDATE {store._table('operation_tasks')} SET parent_task_id=%s WHERE id=%s", (new_parent, task_id))
        return execute(cursor, query, params, **kwargs)

    with patch.object(Cursor, 'execute', transfer):
        yield changed


def parent_lock_observer(batch_ids, run_ids, task_ids):
    require_isolated()
    with store._connect() as observer, observer.cursor() as probe:
        probe.execute("SELECT id,pg_try_advisory_xact_lock(id) AS acquired FROM unnest(%s::bigint[]) item(id) ORDER BY id", (batch_ids,))
        advisory = [row['acquired'] for row in probe.fetchall()]
        probe.execute(f"SELECT id FROM {store._table('operation_runs')} WHERE id=ANY(%s) ORDER BY id FOR UPDATE SKIP LOCKED", (run_ids,))
        unlocked_runs = [row['id'] for row in probe.fetchall()]
        probe.execute(f"SELECT id FROM {store._table('operation_tasks')} WHERE id=ANY(%s) ORDER BY id FOR UPDATE SKIP LOCKED", (task_ids,))
        return advisory, unlocked_runs, [row['id'] for row in probe.fetchall()]
