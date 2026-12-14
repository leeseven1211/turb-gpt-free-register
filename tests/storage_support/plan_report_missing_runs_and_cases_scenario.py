"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage.operations import bulk_common as common
from tests.storage_support.isolation import require_isolated


def completed_report_cache_reuses_result_until_control_or_projection_changes_database_3(batch):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {common.table('operation_batch_controls')} "
                    "SET control_revision=control_revision+1 WHERE batch_id=%s", (batch["id"],))


def completed_report_cache_reuses_result_until_control_or_projection_changes_database_4(target):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {common.table('operation_projection_outbox')}
          (event_key,consumer_kind,target_round_id,source_kind,source_id,source_revision,event_kind)
          VALUES ('report-cache-pending','bulk_target',%s,'target_round',%s,1,'fact_changed')""",
                    (target["id"], target["id"]))
