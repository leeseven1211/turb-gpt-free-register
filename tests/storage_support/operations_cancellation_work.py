"""取消集合的有界写入观测和有限调用方事务。"""
from contextlib import contextmanager
import json
from unittest.mock import patch
from psycopg import Cursor
from core.storage import records
from core.storage.operations import cancellation, common
from tests.storage_support.isolation import require_isolated
from tests.storage_support.operations_cancellation_seed import cancel_fact_snapshot


def _mutation_kind(query):
    if 'jsonb_to_recordset' not in query:
        return None
    if 'expected_status text,event_uuid text' in query:
        return 'cancel'
    if 'AS item(account_id bigint,queued_at text)' in query:
        return 'release'
    if 'source_revision=target.source_revision+1' in query:
        return 'managed'
    return None


@contextmanager
def observe_cancel_writes(*, fail_stage=None):
    require_isolated()
    observed = {'cancel': [], 'release': [], 'managed': [], 'prelocks': [], 'all': [], 'writes': 0}
    execute = Cursor.execute

    def bounded(cursor, query, params=None, **kwargs):
        text = str(query)
        if not observed['cancel'] and 'FOR UPDATE' in text:
            relation = next((name for name in ('registered_accounts', 'operation_tasks', 'operation_runs') if f'"{name}"' in text), None)
            observed['prelocks'].append({'target_lock': 'FOR UPDATE OF target' in text, 'relation': relation, 'size': len(params[0])})
        kind = _mutation_kind(text)
        if kind:
            if kind == fail_stage:
                observed['writes'] += 1
                if observed['writes'] == 2:
                    raise RuntimeError('second chunk failed')
            for value in params or ():
                if isinstance(value, str) and value.startswith('['):
                    size = len(json.loads(value))
                    observed[kind].append(size)
                    if size > 500:
                        raise AssertionError(f'{kind}语句超过500条')
        if 'jsonb_to_recordset' in text:
            observed['all'].extend(len(json.loads(value)) for value in params or () if isinstance(value, str) and value.startswith('['))
        return execute(cursor, query, params, **kwargs)

    with patch.object(Cursor, 'execute', bounded):
        yield observed


class CancellationFacts:
    def __init__(self, connection):
        self.__connection = connection

    def cancel(self, requests):
        return cancellation.cancel_runs_many(self.__connection, requests)

    def snapshot(self, runs, accounts, targets):
        return cancel_fact_snapshot(runs, accounts, targets, conn=self.__connection)

    def write_caller_note(self, note_id):
        self.__connection.execute(f"UPDATE {records._qualified(records.ACCOUNTS)} "
                                  "SET data=data||'{\"caller_note\":\"keep me\"}'::jsonb WHERE id=%s", (note_id,))

    def caller_note(self, note_id):
        return self.__connection.execute(f"SELECT data->>'caller_note' AS note FROM {records._qualified(records.ACCOUNTS)} WHERE id=%s",
                                         (note_id,)).fetchone()['note']

    def discard_cancellation(self):
        self.__connection.rollback()

    def close(self):
        self.__connection = None


@contextmanager
def cancellation_scope():
    require_isolated()
    with common._connect() as conn:
        work = CancellationFacts(conn)
        try:
            yield work
        finally:
            work.close()


def supersede_account_queue_markers(accounts):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {records._qualified(records.ACCOUNTS)} SET data=data||%s::jsonb WHERE id=%s",
                    (json.dumps({'live_check_queued_at': 'newer-queue'}), accounts[0]))
        cur.execute(f"UPDATE {records._qualified(records.ACCOUNTS)} SET data=data||%s::jsonb WHERE id=%s",
                    (json.dumps({'live_check_trigger': 'auto'}), accounts[1]))


def managed_cancel_projection(accounts, targets):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        statuses = []
        if accounts:
            cur.execute(f"SELECT id,live_check_status FROM {records._qualified(records.ACCOUNTS)} WHERE id=ANY(%s) ORDER BY id", (accounts,))
            statuses = list(cur.fetchall())
        cur.execute(f"SELECT source_revision,chain_state FROM {common._table('operation_batch_target_rounds')} WHERE id=ANY(%s)", (targets,))
        revisions = {(row['source_revision'], row['chain_state']) for row in cur.fetchall()}
        cur.execute(f"SELECT target_round_id FROM {common._table('operation_projection_outbox')} WHERE target_round_id=ANY(%s)", (targets,))
        return statuses, revisions, sorted(row['target_round_id'] for row in cur.fetchall())


def cancel_event_count(runs):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) AS n FROM {common._table('operation_events')} WHERE run_id=ANY(%s) AND event_type='run.cancel_requested'",
                    ([row['run_id'] for row in runs],))
        return cur.fetchone()['n']


def run_cancel_states(runs):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT status,cancel_requested_at FROM {common._table('operation_runs')} WHERE id=ANY(%s)", ([row['run_id'] for row in runs],))
        return {(row['status'], row['cancel_requested_at']) for row in cur.fetchall()}


def share_last_running_task(runs, shared_task):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {common._table('operation_runs')} SET task_id=%s,run_no=2,status='running',started_at=now() WHERE id=%s",
                    (shared_task, runs[-1]['run_id']))


def task_cancel_state(task_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT status,current_stage,completed_at FROM {common._table('operation_tasks')} WHERE id=%s", (task_id,))
        return dict(cur.fetchone())
