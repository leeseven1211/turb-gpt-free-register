"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated


def projected_management_target_keeps_selected_run_canonical_diagnostic_database_8(batch):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT result FROM {store._table('operation_batch_target_rounds')} WHERE batch_id=%s",
                    (batch["id"],))
        target = cur.fetchone()["result"]
    return target


def actual_process_claim_finish_and_retry_keeps_task_identity_database_16():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT task_id,run_no FROM {store._table('operation_runs')} ORDER BY id")
        runs = list(cur.fetchall())
    return runs


def control_prevents_claim_and_settles_queue_database_5():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id FROM {store._table('operation_runs')}")
        run_id = cur.fetchone()["id"]
    return run_id


def retention_skips_managed_history_and_still_cleans_old_ordinary_task_database_8():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET completed_at=now()-interval '30 days'")


def actual_completion_child_and_continuation_stay_in_same_round_database_30():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(DISTINCT target_round_id) AS targets,count(*) AS runs FROM {store._table('operation_batch_run_links')}")
        counts = cur.fetchone()
    return counts


def batch_concurrency_is_enforced_by_real_permits_database_7():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id FROM {store._table('operation_runs')} ORDER BY id")
        run_ids = [row["id"] for row in cur.fetchall()]
    return run_ids
