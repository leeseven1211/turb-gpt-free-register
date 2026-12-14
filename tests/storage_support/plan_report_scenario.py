"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from datetime import datetime, timedelta, timezone
import uuid
from core.storage.operations import bulk_common as common
from tests.storage_support.isolation import require_isolated


def rows_database_1(batch_id, round_id):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {common.table('operation_batch_target_rounds')} WHERE batch_id=%s "
                    "AND (%s::bigint IS NULL OR round_id=%s) ORDER BY id", (batch_id, round_id, round_id))
        return [dict(row) for row in cur.fetchall()]


def complete_database_1(batch):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {common.table('operation_batch_controls')} SET state='ended',summary_revision=summary_revision+1 WHERE batch_id=%s", (batch["id"],))
        cur.execute(f"UPDATE {common.table('operation_batch_rounds')} SET state='completed',completed_at=now(),summary_revision=summary_revision+1 WHERE batch_id=%s", (batch["id"],))


def promotion_event_database_4(detail, event_no, run_id):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {common.table('operation_events')}
          (event_uuid,task_id,run_id,source_system,source_id,stage,event_type,message,detail,created_at)
          SELECT %s,task_id,id,'bulk_report_test',%s,'plan_check','promotion.query.recorded','套餐回执样例',%s::jsonb,%s
          FROM {common.table('operation_runs')} WHERE id=%s""",
                    (uuid.uuid4().hex, uuid.uuid4().hex, common.dumps(detail),
                     datetime(2026, 11, 1, tzinfo=timezone.utc) + timedelta(seconds=event_no), run_id))


def cached_reports_are_detached_and_change_after_projection_revision_database_5(batch):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {common.table('operation_batch_controls')} SET summary_revision=summary_revision+1 WHERE batch_id=%s", (batch["id"],))


def historical_event_restores_other_plan_after_summary_list_truncation_database_7(detail, run_id, uid):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {common.table('operation_events')}
          (event_uuid,task_id,run_id,source_system,source_id,stage,event_type,message,detail)
          SELECT %s,task_id,id,'bulk_report_test',%s,'plan_check','promotion.query.recorded','完整套餐回执样例',%s::jsonb
          FROM {common.table('operation_runs')} WHERE id=%s""", (uid, uid, common.dumps(detail), run_id))


def generic_route_serves_nonplan_scope_and_rejects_unknown_operation_database_13(batch):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {common.table('operation_batch_controls')} SET action_key='unsupported_future' WHERE batch_id=%s", (batch["id"],))
