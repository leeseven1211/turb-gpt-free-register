"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import records
from core.storage.operations import bulk, bulk_common as common
from tests.storage_support.isolation import require_isolated


def manual_retry_keeps_root_task_and_owns_new_run_database_5(old):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common.table('operation_runs')} SET status='failed',error_code='test_timeout' WHERE id=%s",
            (old["run_id"],),
        )
        cur.execute(f"UPDATE {common.table('operation_tasks')} SET status='failed' WHERE id=%s", (old["task_id"],))
        records.patch_row(records.ACCOUNTS, old["account_id"], changes={"plan_check_status": "failed"}, conn=conn)
        bulk.record_managed_change(conn, old["target_round_id"])
