"""隔离库中的账号投影来源更正、行版本与实际语句次数。"""
from collections import Counter
from contextlib import contextmanager

from psycopg.rows import dict_row

from core.storage import postgres
from tests.storage_support.account_statement_capture import observe_statements
from tests.storage_support.isolation import require_isolated


@contextmanager
def count_projection_statements():
    schema = require_isolated()
    counts = Counter()

    def observe(statement):
        sql = " ".join(statement.replace('"', '').split())
        if sql.startswith("SELECT ") and f" FROM {schema}.operation_runs " in sql:
            counts["run_reads"] += 1
        if sql.startswith(f"INSERT INTO {schema}.operation_events "):
            counts["event_writes"] += 1
        if sql.startswith(f"INSERT INTO {schema}.operation_runs "):
            counts["run_writes"] += 1

    with observe_statements(observe):
        yield counts


def projected_account_events():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        return conn.execute(
            f"SELECT *,xmin::text AS xmin FROM {postgres.qualified('operation_events')} "
            "WHERE source_system='account_action_events' ORDER BY id",
        ).fetchall()


def correct_account_event(source_id, message):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(
            f"UPDATE {postgres.qualified('account_action_events')} SET message=%s WHERE id=%s",
            (message, int(source_id)),
        )


def pending_sources():
    require_isolated()
    with postgres.connect() as conn:
        table = postgres.qualified('registration_projection_pending')
        if not conn.execute("SELECT to_regclass(%s)", (table,)).fetchone()[0]:
            return []
        return conn.execute(f"SELECT kind,source_id,payload FROM {table} ORDER BY id").fetchall()


def replay_account(account_id):
    require_isolated()
    from core.storage.accounts.token_writes import _replay_session_projection

    _replay_session_projection(account_id)


@contextmanager
def interrupt_projection():
    from unittest.mock import patch
    from core import operation_task_store
    from core.storage.operations import projection

    require_isolated()
    failure = RuntimeError("投影测试故障")
    with patch.object(projection, "sync_account_task", side_effect=failure), patch.object(
        operation_task_store, "sync_registration_job", side_effect=failure,
    ):
        yield


def legacy_projection(task_id):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        return conn.execute(
            f"SELECT t.id,t.status,t.target_status,t.batch_id,r.status AS run_status "
            f"FROM {postgres.qualified('operation_tasks')} t "
            f"JOIN {postgres.qualified('operation_runs')} r ON r.id=t.last_run_id "
            "WHERE t.source_system='account_action_tasks' AND t.source_id=%s", (str(task_id),),
        ).fetchone()


def change_legacy_source(task_id):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(
            f"UPDATE {postgres.qualified('account_action_tasks')} "
            "SET status='success',finished_at='2026-12-16T14:00:00+08:00' WHERE id=%s", (task_id,),
        )


def deactivate_account(account_id):
    require_isolated()
    from core.storage import records

    records.patch_row(records.ACCOUNTS, account_id, {'account_status': 'deactivated'})


def update_source_then_lock_target(task_id, projected_task_id, source_locked, *, account_id=None):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute("SET LOCAL lock_timeout='4s'")
        if account_id is None:
            conn.execute(
                f"UPDATE {postgres.qualified('account_action_tasks')} SET status='success' WHERE id=%s", (task_id,),
            )
        else:
            from core.storage import records

            records.patch_row(records.ACCOUNTS, account_id, {'account_status': 'deactivated'}, conn=conn)
        source_locked.set()
        conn.execute(f"SELECT id FROM {postgres.qualified('operation_tasks')} WHERE id=%s FOR UPDATE", (projected_task_id,))


def legacy_queue(task_id, *, fail=False):
    require_isolated()
    batch_id = legacy_projection(task_id)['batch_id']
    with postgres.connect(row_factory=dict_row) as conn:
        if fail:
            conn.execute(
                f"UPDATE {postgres.qualified('operation_projection_queue')} "
                "SET status='failed',available_at=now()+interval '15 minutes',consecutive_failures=3 WHERE batch_id=%s",
                (batch_id,),
            )
        return conn.execute(
            f"SELECT *,available_at<=now() AS due FROM {postgres.qualified('operation_projection_queue')} WHERE batch_id=%s",
            (batch_id,),
        ).fetchone()


@contextmanager
def change_account_before_session_confirm(account_id):
    from types import SimpleNamespace
    from unittest.mock import patch
    from core.storage.accounts import token_writes

    require_isolated()
    original = token_writes._confirm_session_source
    state = SimpleNamespace(calls=0)

    def changed(*args, **kwargs):
        state.calls += 1
        if state.calls == 1:
            deactivate_account(account_id)
        return original(*args, **kwargs)

    with patch.object(token_writes, '_confirm_session_source', changed):
        yield state


@contextmanager
def change_account_before_session_projection(account_id):
    from unittest.mock import patch
    from core.storage.accounts import token_writes

    require_isolated()
    original = token_writes._sync_session_jobs

    def changed(account, email):
        deactivate_account(account_id)
        return original(account, email)

    with patch.object(token_writes, '_sync_session_jobs', changed):
        yield


@contextmanager
def pause_account_projection(*, after_write=False):
    from threading import Event
    from types import SimpleNamespace
    from unittest.mock import patch
    from core.storage.operations import projection_account

    require_isolated()
    name = '_upsert_account_task' if after_write else '_lock_existing_projection_queue'
    original = getattr(projection_account, name)
    state = SimpleNamespace(entered=Event(), resume=Event(), calls=0)

    def paused(*args, **kwargs):
        state.calls += 1
        result = original(*args, **kwargs) if after_write else None
        if state.calls == 1:
            state.entered.set()
            if not state.resume.wait(15):
                raise AssertionError('等待账号投影测试继续超时')
        return result if after_write else original(*args, **kwargs)

    with patch.object(projection_account, name, paused):
        try:
            yield state
        finally:
            state.resume.set()
