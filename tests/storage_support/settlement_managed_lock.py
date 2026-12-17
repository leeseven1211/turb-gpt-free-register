"""受管终态锁链的真实连接、等待和保存点释放取证。"""
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
from threading import get_ident
from time import monotonic, sleep
from unittest.mock import patch

from psycopg import Cursor

from core.storage.operations import common, settlement_managed_lock, settlement_receipts, settlement_write_fences, store
from tests.storage_support.isolation import require_isolated


def acquire(origin, intent, domain, *, old=False, repeatable=False):
    require_isolated()
    with common.settlement_scope(domain), common._connect() as conn, conn.cursor() as cur:
        if repeatable:
            cur.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ')
        settlement_write_fences._permit_fence(cur, origin, domain)
        if old:
            target = settlement_write_fences._lock_original_managed_target(cur, origin)
            result = target, settlement_write_fences._lock_origin(conn, cur, origin, managed=target)
        else:
            result = settlement_managed_lock._try_lock_managed_origin(conn, intent, origin)
        if result is None:
            return None
        target, locked_run = result
        receipt = settlement_receipts._read_cur(cur, intent, origin)
        run = (None if receipt is not None else
               settlement_write_fences._first_write_fence(cur, intent, origin, locked_run=locked_run))
        return {'target': target, 'run': run, 'receipt': receipt}


@contextmanager
def measured():
    require_isolated()
    original, owner, result = Cursor.execute, get_ident(), {'queries': []}

    def observed(cursor, query, params=None, **kwargs):
        if get_ident() == owner:
            result['queries'].append(str(query))
        return original(cursor, query, params, **kwargs)

    with patch.object(Cursor, 'execute', observed):
        yield result


def query_count(measured):
    return sum(query.startswith(('SELECT ', 'WITH ')) for query in measured['queries'])


@contextmanager
def target_lock(origin):
    require_isolated()
    with store._connect() as conn:
        conn.execute(f"SELECT target.id FROM {store._table('operation_batch_target_rounds')} target "
                     f"JOIN {store._table('operation_batch_run_links')} link ON link.target_round_id=target.id "
                     'WHERE link.run_id=%s FOR UPDATE OF target', (origin['run_id'],)).fetchone()
        yield conn


def wait_for_target_wait():
    require_isolated()
    deadline = monotonic() + 3
    while monotonic() < deadline:
        with store._connect() as conn:
            row = conn.execute("SELECT EXISTS(SELECT 1 FROM pg_stat_activity WHERE pid<>pg_backend_pid() "
                "AND wait_event_type='Lock' AND query LIKE 'WITH terminal_located_run AS MATERIALIZED%') AS yes").fetchone()
        if row['yes']:
            return
        sleep(.01)
    raise AssertionError('受管终态没有进入目标锁等待')


def add_lease_while_locked(conn, origin):
    require_isolated()
    conn.execute(f"INSERT INTO {store._table('account_operation_leases')} "
        '(account_id,resource_family,run_id,lease_token,expires_at) '
        f"SELECT account_id,'late-isolated-family',run_id,'late-isolated-token',expires_at "
        f"FROM {store._table('account_operation_leases')} WHERE run_id=%s", (origin['run_id'],))


def change_task_while_locked(conn, origin, task_id):
    require_isolated()
    conn.execute(f"UPDATE {store._table('operation_runs')} SET task_id=%s,run_no=(SELECT "
        f"COALESCE(MAX(run_no),0)+1 FROM {store._table('operation_runs')} WHERE task_id=%s) WHERE id=%s",
        (task_id, task_id, origin['run_id']))


def change_while_waiting(origin, intent, domain, *, change, task_id=None):
    """并发连接留在测试数据层，不向领域测试返回事务句柄。"""
    require_isolated()
    with ThreadPoolExecutor(max_workers=1) as pool:
        with target_lock(origin) as blocked:
            future = pool.submit(acquire, origin, intent, domain)
            wait_for_target_wait()
            if change == 'lease':
                add_lease_while_locked(blocked, origin)
            elif change == 'task':
                change_task_while_locked(blocked, origin, task_id)
            else:
                raise ValueError(change)
        return future.result(timeout=3)


def fallback_releases_locks(origin, intent, domain):
    require_isolated()
    from core.storage.operations import settlement_managed_lock as candidate
    original = candidate._context

    def reject(rows, identity):
        original(rows, identity)
        raise candidate._Fallback()

    with common.settlement_scope(domain), common._connect() as conn:
        with conn.cursor() as cur:
            settlement_write_fences._permit_fence(cur, origin, domain)
        with patch.object(candidate, '_context', reject):
            result = candidate._try_lock_managed_origin(conn, intent, origin)
        with store._connect() as peer:
            peer.execute(f"SELECT target.id FROM {store._table('operation_batch_target_rounds')} target "
                f"JOIN {store._table('operation_batch_run_links')} link ON link.target_round_id=target.id "
                'WHERE link.run_id=%s FOR UPDATE OF target NOWAIT', (origin['run_id'],)).fetchone()
            peer.execute(f"SELECT account.id FROM {store._table('registered_accounts')} account "
                f"JOIN {store._table('operation_runs')} run ON run.account_id=account.id "
                'WHERE run.id=%s FOR UPDATE OF account NOWAIT', (origin['run_id'],)).fetchone()
            peer.execute(f"SELECT task.id FROM {store._table('operation_tasks')} task "
                f"JOIN {store._table('operation_runs')} run ON run.task_id=task.id "
                'WHERE run.id=%s FOR UPDATE OF task,run NOWAIT', (origin['run_id'],)).fetchone()
        return result
