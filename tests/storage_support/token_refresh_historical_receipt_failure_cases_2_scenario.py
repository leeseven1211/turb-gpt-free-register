from psycopg.types.json import Jsonb
"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated


def historical_receipt_failure_matches_counts_filters_and_retry_members_database_12(batch, legacy, target):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_batch_target_rounds')} SET outcome='attention_required',result=%s WHERE id=%s",
                    (Jsonb(legacy), target["target_round_id"]))
        for table in ("operation_batch_controls", "operation_batch_rounds"):
            cur.execute(f"UPDATE {store._table(table)} SET counts=%s,metrics=%s WHERE batch_id=%s",
                        (Jsonb({"attention_required": 1}), Jsonb({"account.token_refresh.unconfirmed": 1}), batch["id"]))
        cur.execute(f"UPDATE {store._table('operation_selection_targets')} SET current_contribution=%s WHERE id=%s",
                    (Jsonb({"attention_required": 1}), target["id"]))
