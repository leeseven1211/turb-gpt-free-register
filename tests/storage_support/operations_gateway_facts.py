"""Durable Gateway 回归的租约、远端意图和原生候选事实。"""
from core.storage.operations import store as operation
from tests.storage_support.isolation import require_isolated


def lease_count(run_id):
    require_isolated()
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) AS n FROM {operation._table('account_operation_leases')} WHERE run_id=%s", (run_id,))
        return cur.fetchone()["n"]


def expire_account_lease(run_id):
    require_isolated()
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {operation._table('account_operation_leases')} SET expires_at=now()-interval '1 minute' WHERE run_id=%s",
                    (run_id,))


def delete_account_lease(run_id):
    require_isolated()
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(f"DELETE FROM {operation._table('account_operation_leases')} WHERE run_id=%s", (run_id,))


def stale_task_failed(task_id):
    require_isolated()
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {operation._table('operation_tasks')} SET status='failed' WHERE id=%s", (int(task_id),))


def replace_remote_intent(run_id, intent):
    require_isolated()
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {operation._table('operation_runs')} SET data=jsonb_set(data,'{{remote_intent}}',%s::jsonb) WHERE id=%s",
                    (operation._json(intent), run_id))


def create_dispatch_candidate(projection):
    require_isolated()
    run_id = int(projection["id"])
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT setval(pg_get_serial_sequence(%s, 'id'), %s, false)",
                    (operation._table("operation_runs"), run_id))
        return operation.create_runtime_task(task_type=projection["task_type"], account_id=None, email="",
            source_system=projection.get("source_system") or "native_operations", source_id=f"dispatcher-fixture:{run_id}",
            data=dict(projection.get("data") or {}), conn=conn)


def terminal_receipt_count(run_id):
    require_isolated()
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) AS n FROM {operation._table('operation_settlement_receipts')} "
                    "WHERE run_id=%s AND transition_kind='terminal'", (run_id,))
        return cur.fetchone()["n"]
