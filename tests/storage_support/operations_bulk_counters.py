"""批量回执测试专用计数器，不向测试回传连接。"""
from contextlib import contextmanager
from unittest.mock import patch

from core.storage.operations.bulk_work import _connection
from core.storage.operations import bulk_mutations as commands, store as operation
from tests.storage_support.isolation import require_isolated


def initialize_counters():
    require_isolated()
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(f"CREATE TABLE IF NOT EXISTS {operation._table('test_bulk_counters')} "
                    "(id bigint PRIMARY KEY, value integer NOT NULL DEFAULT 0)")


def increment(work, chunk):
    require_isolated()
    with _connection(work).cursor() as cur:
        cur.execute(f"INSERT INTO {operation._table('test_bulk_counters')} (id,value) "
                    "SELECT value,1 FROM unnest(%s::bigint[]) value "
                    "ON CONFLICT(id) DO UPDATE SET value=test_bulk_counters.value+1", (list(chunk),))


def counter_snapshot():
    require_isolated()
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id,value FROM {operation._table('test_bulk_counters')} ORDER BY id")
        return {row['id']: row['value'] for row in cur.fetchall()}


def mutation_persistence_counts():
    require_isolated()
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) AS n FROM {operation._table('operation_bulk_mutation_commands')}")
        commands_count = cur.fetchone()['n']
        cur.execute(f"SELECT count(*) AS n FROM {operation._table('operation_tasks')} WHERE task_type='bulk_mutation'")
        return commands_count, cur.fetchone()['n']


def make_run_immediately_retryable(run_id):
    require_isolated()
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {operation._table('operation_runs')} SET next_attempt_at=NULL WHERE id=%s", (run_id,))


def supersede_execution(run_id):
    require_isolated()
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {operation._table('operation_runs')} SET execution_id='new-owner' WHERE id=%s", (run_id,))


@contextmanager
def fail_armed_commit(armed):
    """在真实事务退出前注入连接故障，令业务写入和回执一同回滚。"""
    require_isolated()
    from psycopg import OperationalError
    original = commands.common._connect

    @contextmanager
    def fail_commit_once():
        with original() as conn:
            yield conn
            if armed():
                raise OperationalError('synthetic commit failure')

    with patch.object(commands.common, '_connect', fail_commit_once):
        yield


@contextmanager
def capture_chunk_targets():
    require_isolated()
    seen = []
    actual = commands._chunk_command

    def capture(cur, command_id, index):
        row = actual(cur, command_id, index)
        seen.append(row)
        return row

    with patch.object(commands, '_chunk_command', capture):
        yield seen


def expire_recovery_heartbeat(run_id):
    require_isolated()
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {operation._table('operation_runs')} "
                    "SET heartbeat_at=now()-interval '30 minutes' WHERE id=%s", (run_id,))


def target_lease_count(run_ids):
    require_isolated()
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) AS n FROM {operation._table('account_operation_leases')} WHERE run_id=ANY(%s)", (list(run_ids),))
        return cur.fetchone()["n"]


def clear_codex_asset_state(account_id):
    require_isolated()
    from core.storage import records
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {records._qualified(records.ACCOUNTS)} SET codex_status=NULL,codex_credential_state=NULL WHERE id=%s",
                    (account_id,))


def command_task_current_run(task_id):
    require_isolated()
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT last_run_id FROM {operation._table('operation_tasks')} WHERE id=%s", (int(task_id),))
        return cur.fetchone()["last_run_id"]


def replace_command_execution(run_id):
    require_isolated()
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {operation._table('operation_runs')} SET execution_id='replacement' WHERE id=%s", (run_id,))
