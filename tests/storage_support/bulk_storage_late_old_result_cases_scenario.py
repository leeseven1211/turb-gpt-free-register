"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage.operations import bulk, bulk_common as common
from tests.storage_support.isolation import require_isolated


def late_old_result_does_not_overwrite_current_round_or_metrics_database_12(old):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common.table('operation_runs')} SET status='failed',result_summary='{{}}',error_code='late_correction' WHERE id=%s",
            (old["run_id"],),
        )
        bulk.record_managed_change(conn, old["target_round_id"])
