"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from psycopg.types.json import Jsonb
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated


def real_handler_confirms_writeback_and_round_projection_database_15(task_id):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id,data FROM {store._table('operation_runs')} WHERE task_id=%s ORDER BY run_no DESC", (task_id,))
        rows = list(cur.fetchall())
    return rows


def historical_generic_reason_uses_current_classifier_for_filter_and_retry_database_9(row, stored):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_batch_target_rounds')} SET reason_code='request_unknown',result=%s WHERE id=%s",
                    (Jsonb(stored), row["target_round_id"]))


def historical_partial_result_matches_current_round_and_global_counts_database_7(batch, run_id, target):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_runs')} SET result_summary=result_summary || %s::jsonb WHERE id=%s",
                    (Jsonb({"requested_status": "partial_success"}), run_id))
        cur.execute(f"UPDATE {store._table('operation_batch_target_rounds')} SET outcome='attention_required',applied_contribution=%s WHERE id=%s",
                    (Jsonb({"attention_required": 1}), target["target_round_id"]))
        cur.execute(f"UPDATE {store._table('operation_selection_targets')} SET current_contribution=%s WHERE id=%s",
                    (Jsonb({"attention_required": 1}), target["id"]))
        for table in ("operation_batch_controls", "operation_batch_rounds"):
            cur.execute(f"UPDATE {store._table(table)} SET counts=%s WHERE batch_id=%s",
                        (Jsonb({"attention_required": 1}), batch["id"]))
