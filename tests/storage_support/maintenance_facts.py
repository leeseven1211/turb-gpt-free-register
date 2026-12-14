"""固定领域的数据库准备与独立观测，仅供隔离测试。"""
from contextlib import contextmanager
from core.storage import postgres
from core.storage.teams import repository
from tests.storage_support.isolation import require_isolated



def pending_and_expired_lease_use_database_time_fixture():
    require_isolated()
    with repository.transaction() as conn:
        conn.execute(f"UPDATE {repository.table('team_outbox')} SET lease_until = now() - interval '1 second'")


def admission_closed_before_processing_leaves_claim_for_lease_recovery_fixture():
    require_isolated()
    with repository.transaction() as conn:
        conn.execute(f"UPDATE {repository.table('team_outbox')} SET lease_until = now() - interval '1 second'")


def legacy_terminal_skips_existing_history_and_retry_writes_once_facts(old):
    require_isolated()
    with repository.transaction() as conn:
        row = conn.execute(f"""SELECT * FROM {repository.table('operation_settlement_cleanup')}
            WHERE run_id=%s AND action_kind='run_log'""", (old['run_id'],)).fetchone()
    return row


@contextmanager
def rollback_notification():
    require_isolated()
    from core.storage.teams import repository
    with repository.transaction() as conn:
        repository.enqueue_outbox('team_sync', 'team', 1, {}, dedupe_key='rollback', conn=conn)
        yield
        raise RuntimeError('回滚')


@contextmanager
def two_pending_notifications():
    require_isolated()
    from core.storage.teams import repository
    with repository.transaction() as conn:
        for i in range(2):
            repository.enqueue_outbox('team_sync', 'team', i + 1, {}, dedupe_key=str(i), conn=conn)
        yield


def signal_current_schema():
    require_isolated()
    from core.storage.teams import notifications
    with postgres.connect() as conn:
        notifications.signal_change(conn)


def idle_fact_counts():
    require_isolated()
    names = ('operation_tasks', 'operation_runs', 'operation_events', 'operation_execution_permits',
             'operation_settlement_receipts', 'operation_settlement_cleanup')
    counts = []
    for name in names:
        with postgres.connect() as conn:
            counts.append(conn.execute(f'SELECT count(*) FROM {postgres.qualified(name)}').fetchone()[0])
    return counts


def task_count():
    require_isolated()
    with postgres.connect() as conn:
        return conn.execute(f"SELECT count(*) FROM {postgres.qualified('operation_tasks')}").fetchone()[0]


def run_count():
    require_isolated()
    with postgres.connect() as conn:
        return conn.execute(f"SELECT count(*) FROM {postgres.qualified('operation_runs')}").fetchone()[0]
