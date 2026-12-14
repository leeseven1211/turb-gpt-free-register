"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage.operations import bulk_common as common
from tests.storage_support.isolation import require_isolated


def all_other_catalog_operations_share_counts_timing_and_scope_metrics_database_3(batch, metric):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {common.table('operation_batch_controls')} SET metrics=%s::jsonb WHERE batch_id=%s",
                    (common.dumps({metric: 2}), batch["id"]))
        cur.execute(f"UPDATE {common.table('operation_batch_rounds')} SET metrics=%s::jsonb WHERE id=%s",
                    (common.dumps({metric: 1}), batch["round_id"]))
