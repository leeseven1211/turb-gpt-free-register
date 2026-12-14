"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage.operations import bulk_common as common
from tests.storage_support.isolation import require_isolated


def frozen_policy_evidence_and_parent_foreign_key_remain_protected_database_3(selected):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"DELETE FROM {common.table('operation_selections')} WHERE id=%s", (selected["id"],))


def eligibility_and_baseline_share_the_insert_statement_snapshot_database_2():
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"DROP TRIGGER policy_source_change ON {common.table('operation_selection_targets')}")


def current_and_historical_batch_sources_keep_scope_and_consumed_evidence_database_4(middle_target):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {common.table('operation_selection_targets')} SET match_evidence='{{}}'::jsonb WHERE id=%s",
                    (middle_target,))
