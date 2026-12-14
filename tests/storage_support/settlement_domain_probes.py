"""结算跨schema、托管目标与取消锁顺序的固定数据库探针。"""
from contextlib import contextmanager
from unittest.mock import patch
from psycopg.rows import dict_row
from core.storage import postgres
from core.storage.operations import common, settlements, settlement_receipts
from core.storage.operations import bulk
from tests.storage_support.isolation import require_isolated
from tests.storage_support.bulk_native_submitter import submitter


def process_batch(batch_id):
    require_isolated()
    return bulk.process_batch(batch_id, submitter)


def borrowed_cleanup_blocks(origin, domain):
    require_isolated()
    with postgres.connect() as conn:
        return settlements.cleanup_blocks_permit(origin["permit_id"], origin["execution_id"], domain=domain, conn=conn)


@contextmanager
def target_lock(target_id):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id FROM {common._table('operation_batch_target_rounds')} WHERE id=%s FOR UPDATE", (target_id,))
        yield


@contextmanager
def observe_permit_fence(worker_pid, ready):
    require_isolated()
    original = settlements._permit_fence

    def fence(cur, *args, **kwargs):
        result = original(cur, *args, **kwargs)
        worker_pid.append(cur.connection.info.backend_pid)
        ready.set()
        return result

    with patch.object(settlement_receipts, "_permit_fence", side_effect=fence):
        yield


@contextmanager
def cancellation_lock(run_id):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id FROM {common._table('operation_runs')} WHERE id=%s FOR UPDATE", (run_id,))
        class Probe:
            def task_lock(self, task_id):
                cur.execute(f"SELECT id FROM {common._table('operation_tasks')} WHERE id=%s FOR UPDATE NOWAIT", (task_id,))
        yield Probe()


def split_task_account(operation_schema, task_id):
    require_isolated(operation_schema.removesuffix('_create'))
    from tools.test_isolated import _validate_schema
    _validate_schema(operation_schema)
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(f'SELECT account_id FROM "{operation_schema}"."operation_tasks" WHERE id=%s', (task_id,))
        return cur.fetchone()["account_id"]


def correct_diagnostic(domain, run_id, revised):
    require_isolated()
    with common.settlement_scope(domain), common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {common._table('operation_runs')} "
                    "SET diagnostic=%s::jsonb, diagnostic_revision=2, diagnostic_updated_at=now() WHERE id=%s",
                    (settlements._json(revised), int(run_id)))
