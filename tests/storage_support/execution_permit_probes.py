"""执行许可结算的独立快照和依赖回调锁顺序探针。"""
from contextlib import contextmanager
from psycopg.rows import dict_row
from core.storage import postgres
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


@contextmanager
def settlement_snapshot(execution):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        class Snapshot:
            def receipt_count(self):
                cur.execute(f"SELECT count(*) FROM {common._table('operation_settlement_receipts')} "
                            "WHERE permit_id=%s AND execution_id=%s", (execution.permit_id, execution.execution_id))
                return cur.fetchone()[0]

            def receipt_count_and_kind(self):
                cur.execute(f"SELECT count(*),min(transition_kind) FROM {common._table('operation_settlement_receipts')} "
                            "WHERE permit_id=%s AND execution_id=%s", (execution.permit_id, execution.execution_id))
                return cur.fetchone()

            def running_events(self, run_id):
                cur.execute(f"SELECT count(*) FROM {common._table('operation_events')} WHERE run_id=%s AND event_type='run.running'", (run_id,))
                return cur.fetchone()[0]

            def success_events(self, run_id):
                cur.execute(f"SELECT count(*) FROM {common._table('operation_events')} WHERE run_id=%s AND event_type='run.success'", (run_id,))
                return cur.fetchone()[0]

            def permit_released(self):
                cur.execute(f"SELECT released_at IS NOT NULL FROM {postgres.qualified('operation_execution_permits')} "
                            "WHERE permit_id=%s AND execution_id=%s", (execution.permit_id, execution.execution_id))
                return cur.fetchone()[0]
        yield Snapshot()


@contextmanager
def dependency_callback_connections():
    require_isolated()
    from unittest.mock import patch

    @contextmanager
    def callback_connection():
        with postgres.connect(row_factory=dict_row) as conn:
            conn.execute("SET application_name TO 'permit-dependency-lock-test'")
            yield conn

    with patch.object(common, "_connect", callback_connection):
        yield


@contextmanager
def hold_parent_run(run_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id FROM {postgres.qualified('operation_runs')} WHERE id=%s FOR UPDATE", (run_id,))
        class Probe:
            def callback_waiting(self):
                with postgres.connect() as other, other.cursor() as cursor:
                    cursor.execute("SELECT EXISTS(SELECT 1 FROM pg_stat_activity WHERE application_name='permit-dependency-lock-test' AND wait_event_type='Lock')")
                    return bool(cursor.fetchone()[0])

            def try_task_lock(self, task_id):
                cur.execute(f"SELECT id FROM {postgres.qualified('operation_tasks')} WHERE id=%s FOR UPDATE NOWAIT", (task_id,))
                return cur.fetchone()[0]
        yield Probe()
