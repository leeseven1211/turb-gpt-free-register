"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import postgres
from core.storage.operations import store as operation
from tests.storage_support.isolation import require_isolated


def expired_lease_cannot_write_database_2(context):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {operation._table('account_operation_leases')} SET expires_at=now()-interval '1 second' WHERE run_id=%s",
                    (context.execution_fence["run_id"],))


def replaced_database_1(context):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {operation._table('operation_runs')} SET execution_id=%s WHERE id=%s",
                    ("replacement-worker", context.execution_fence["run_id"]))
