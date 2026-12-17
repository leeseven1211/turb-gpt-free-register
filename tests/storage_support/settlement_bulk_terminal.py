"""同步账号链钩子的隔离事实、对照与多连接事务编排。"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
from threading import Event, get_ident
import time
from unittest.mock import patch
from uuid import uuid4

from core.storage.operations import bulk_run_ownership, settlements, store
from tests.storage_support.isolation import require_isolated


def _target(conn, ticket, *, lock=False):
    return dict(conn.execute(f"SELECT target.* FROM {store._table('operation_batch_target_rounds')} target "
        f"JOIN {store._table('operation_batch_run_links')} link ON link.target_round_id=target.id "
        "WHERE link.run_id_snapshot=%s" + (' FOR UPDATE OF target' if lock else ''),
        (ticket['run_id'],)).fetchone())


def _facts(conn, target_id):
    target = dict(conn.execute(f"SELECT chain_state,chain_started_at,chain_closed_at,source_revision "
        f"FROM {store._table('operation_batch_target_rounds')} WHERE id=%s", (target_id,)).fetchone())
    events = conn.execute(f"SELECT event_key,consumer_kind,target_round_id,source_kind,source_id,source_revision,event_kind "
        f"FROM {store._table('operation_projection_outbox')} WHERE target_round_id=%s AND source_revision=%s",
        (target_id, target['source_revision'])).fetchall()
    return {'target': target, 'events': [dict(row) for row in events]}


def facts(ticket):
    require_isolated()
    with store._connect() as conn:
        return _facts(conn, _target(conn, ticket)['id'])


@contextmanager
def measure_hook():
    require_isolated()
    from psycopg import Cursor
    from core.storage.operations import settlement_bulk_terminal as implementation
    result, owner = {'calls': 0, 'statements': 0}, get_ident()
    original, execute = implementation._record_locked_terminal_change, Cursor.execute
    active = False

    def observed(cursor, query, *args, **kwargs):
        if active and get_ident() == owner:
            result['statements'] += 1
        return execute(cursor, query, *args, **kwargs)

    def call(*args, **kwargs):
        nonlocal active
        result['calls'] += 1
        active = True
        try:
            return original(*args, **kwargs)
        finally:
            active = False
    with patch.object(Cursor, 'execute', observed), patch.object(implementation, '_record_locked_terminal_change', call):
        yield result


@contextmanager
def suppress_sink(table):
    require_isolated()
    actions = {'operation_batch_target_rounds': 'UPDATE', 'operation_projection_outbox': 'INSERT'}
    if table not in actions:
        raise ValueError(table)
    with store._connect() as conn:
        conn.execute(f"CREATE FUNCTION {store._table('test_skip_bulk_terminal')}() RETURNS trigger "
                     "LANGUAGE plpgsql AS 'BEGIN RETURN NULL; END'")
        conn.execute(f"CREATE TRIGGER test_skip_bulk_terminal BEFORE {actions[table]} ON {store._table(table)} "
                     f"FOR EACH ROW EXECUTE FUNCTION {store._table('test_skip_bulk_terminal')}()")
    try:
        yield
    finally:
        with store._connect() as conn:
            conn.execute(f"DROP TRIGGER test_skip_bulk_terminal ON {store._table(table)}")
            conn.execute(f"DROP FUNCTION {store._table('test_skip_bulk_terminal')}()")


def seed_next_event(ticket, *, wrong):
    require_isolated()
    with store._connect() as conn:
        target = _target(conn, ticket)
        revision = target['source_revision'] + 1
        conn.execute(f"INSERT INTO {store._table('operation_projection_outbox')} "
            "(event_key,consumer_kind,target_round_id,source_kind,source_id,source_revision,event_kind) "
            "VALUES (%s,'bulk_target',%s,'target_round',%s,%s,'fact_changed')",
            (f"bulk_target:target_round:{target['id']}:{revision}:fact_changed", target['id'],
             target['id'] + int(wrong), revision))


def _add_run(conn, target, *, relation, status='success', awaiting=False):
    unique = uuid4().hex
    task = conn.execute(f"INSERT INTO {store._table('operation_tasks')} "
        "(task_uuid,source_system,source_id,batch_id,task_type,target_type,requested_action) "
        "VALUES (%s,'bulk_terminal_test',%s,%s,'plan_check','account','plan_check') RETURNING id",
        (unique, unique, target['batch_id'])).fetchone()['id']
    run = conn.execute(f"INSERT INTO {store._table('operation_runs')} "
        "(run_uuid,task_id,run_no,source_system,source_id,status,batch_id,result_summary) "
        "VALUES (%s,%s,1,'bulk_terminal_test',%s,%s,%s,%s::jsonb) RETURNING id",
        (unique, task, unique, status, target['batch_id'], json.dumps({'awaiting_steps': ['at']} if awaiting else {}))).fetchone()['id']
    conn.execute(f"INSERT INTO {store._table('operation_batch_run_links')} "
        "(target_round_id,task_id,run_id,task_id_snapshot,run_id_snapshot,step_key,execution_generation,relation) "
        "VALUES (%s,%s,%s,%s,%s,%s,100,%s)", (target['id'], task, run, task, run, unique, relation))
    return task, run, unique


def _dependency(conn, task, source, *, parent_run, status):
    conn.execute(f"INSERT INTO {store._table('operation_task_dependencies')} "
        "(parent_source_system,parent_source_id,child_source_system,child_source_id,dependency_type,status,payload) "
        "VALUES ('bulk_terminal_test',%s,'isolated_child',%s,'isolated',%s,%s::jsonb)",
        (source, uuid4().hex, status, json.dumps({} if parent_run is None else {'parent_run_id': parent_run})))


class _Rollback(Exception):
    pass


def compare_history(ticket):
    require_isolated()
    from core.storage.operations.settlement_bulk_terminal import _record_locked_terminal_change
    cases = ['simple', 'active_child', 'finished_child', 'awaiting_missing', 'awaiting_completed',
             'awaiting_wrong_parent', 'legacy_dependency', 'external_dependency', 'cancelled', 'no_owned_runs']
    result = []
    with store._connect() as conn:
        try:
            for case in cases:
                try:
                    with conn.transaction():
                        target = _target(conn, ticket, lock=True)
                        conn.execute(f"UPDATE {store._table('operation_runs')} SET status='success' WHERE id=%s", (ticket['run_id'],))
                        if case in {'active_child', 'finished_child'}:
                            _add_run(conn, target, relation='owned_child', status='running' if case == 'active_child' else 'success')
                        if case.startswith('awaiting_') or case in {'legacy_dependency', 'external_dependency'}:
                            task, run, source = _add_run(conn, target, relation=(
                                'external_blocker' if case == 'external_dependency' else 'owned_continuation'), awaiting=case.startswith('awaiting_'))
                            if case != 'awaiting_missing':
                                _dependency(conn, task, source,
                                    parent_run=None if case == 'legacy_dependency' else str(run + (case == 'awaiting_wrong_parent')),
                                    status='waiting' if case in {'legacy_dependency', 'external_dependency'} else 'completed')
                        if case == 'cancelled':
                            conn.execute(f"UPDATE {store._table('operation_batch_target_rounds')} SET admission_state='cancelled' WHERE id=%s", (target['id'],))
                            target['admission_state'] = 'cancelled'
                        if case == 'no_owned_runs':
                            conn.execute(f"UPDATE {store._table('operation_batch_run_links')} SET relation='external_blocker' WHERE target_round_id=%s", (target['id'],))
                        try:
                            with conn.transaction():
                                bulk_run_ownership.record_managed_change(conn, target['id'])
                                old = _facts(conn, target['id'])
                                raise _Rollback()
                        except _Rollback:
                            pass
                        _record_locked_terminal_change(conn, target)
                        result.append((case, old, _facts(conn, target['id'])))
                        raise _Rollback()
                except _Rollback:
                    pass
        finally:
            conn.rollback()
    return result


def locked_target_rollback(ticket, intent, domain, *, commit_child=False):
    require_isolated()
    from core.storage.operations import settlement_receipts
    entered, worker = Event(), {}
    original = settlement_receipts._lock_original_managed_target
    original_fast = settlement_receipts._try_lock_managed_origin

    def observed(cursor, origin):
        worker['pid'] = cursor.connection.info.backend_pid
        entered.set()
        return original(cursor, origin)

    def observed_fast(connection, request, origin):
        worker['pid'] = connection.info.backend_pid
        entered.set()
        return original_fast(connection, request, origin)

    with ThreadPoolExecutor(max_workers=1) as pool, store._connect() as holder:
        target = _target(holder, ticket, lock=True)
        holder.execute(f"UPDATE {store._table('operation_batch_target_rounds')} "
                       "SET source_revision=source_revision+7 WHERE id=%s", (target['id'],))
        if commit_child:
            _add_run(holder, target, relation='owned_continuation', status='running')
        with patch.object(settlement_receipts, '_lock_original_managed_target', observed), \
                patch.object(settlement_receipts, '_try_lock_managed_origin', observed_fast):
            future = pool.submit(settlements.submit_intent, intent, domain=domain)
            if not entered.wait(3):
                raise AssertionError('终态线程未进入原目标锁')
            until, blocked = time.monotonic() + 3, False
            with store._connect() as observer:
                while time.monotonic() < until:
                    blocked = observer.execute('SELECT %s=ANY(pg_blocking_pids(%s)) AS blocked',
                        (holder.info.backend_pid, worker['pid'])).fetchone()['blocked']
                    if blocked:
                        break
                    time.sleep(.01)
            if commit_child:
                holder.commit()
            else:
                holder.rollback()
            acknowledgement = future.result(timeout=5)
    return blocked, acknowledgement, facts(ticket)
