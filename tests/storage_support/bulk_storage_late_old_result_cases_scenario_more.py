"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage.operations import bulk, bulk_common as common
from tests.storage_support.isolation import require_isolated


def late_old_result_does_not_overwrite_current_round_or_metrics_database_1(old, summary):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common.table('operation_runs')} SET status='success',result_summary=%s::jsonb WHERE id=%s",
            (common.dumps(summary), old["run_id"]),
        )
        cur.execute(f"UPDATE {common.table('operation_tasks')} SET status='success' WHERE id=%s", (old["task_id"],))
        bulk.record_managed_change(conn, old["target_round_id"])


def frozen_members_reject_identity_mutation_and_relationship_mixup_database_3(one):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common.table('operation_selection_targets')} SET target_id=9999 WHERE id=%s", (one["id"],)
        )


def frozen_members_reject_identity_mutation_and_relationship_mixup_database_4(first, two):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common.table('operation_batch_target_rounds')} SET canonical_target_id=%s WHERE batch_id=%s",
            (two["id"], first["id"]),
        )


def statement_guard_replaces_legacy_row_guard_and_rolls_back_all_changed_members_database_5(selected):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""UPDATE {common.table('operation_selection_targets')}
          SET baseline=jsonb_build_object('changed',true) WHERE selection_id=%s""", (selected["id"],))


def statement_guard_replaces_legacy_row_guard_and_rolls_back_all_changed_members_database_6(targets):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {common.table('operation_selection_targets')} SET id=DEFAULT WHERE id=%s",
                    (targets[0]["id"],))
