"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""

from copy import deepcopy
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


def rule_input_change_conflicts_without_changing_applied_snapshot_on_read_database_6(run_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common._table('operation_runs')} SET result_summary=jsonb_set(result_summary,'{{mutation_submitted}}','true') WHERE id=%s",
            (run_id,),
        )


def undo_adds_revision_and_preserves_every_original_business_field_database_10(applied, run_id):
    from core.storage.operations.diagnostic_undo import undo_diagnostic_correction_cur

    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        replay = undo_diagnostic_correction_cur(
            cur, run_id=run_id, target_audit_id=applied["audit_id"], change_key="undo"
        )
        cur.execute(
            f"SELECT from_revision,to_revision,rule_context FROM {common._table('operation_diagnostic_revisions')} ORDER BY id"
        )
        audits = cur.fetchall()
    return audits, replay


def undo_skips_after_later_revision_without_rewriting_events_database_8(applied, run_id):
    from core.storage.operations.diagnostic_undo import undo_diagnostic_correction_cur

    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {common._table('operation_events')} WHERE run_id=%s ORDER BY id", (run_id,))
        events = deepcopy(cur.fetchall())
        result = undo_diagnostic_correction_cur(
            cur, run_id=run_id, target_audit_id=applied["audit_id"], change_key="late-undo"
        )
        cur.execute(f"SELECT * FROM {common._table('operation_events')} WHERE run_id=%s ORDER BY id", (run_id,))
        observed_1 = cur.fetchall()
    return result, events, observed_1


def pending_preview_bulk_correction_and_bulk_undo_keep_original_facts_database_18(original_events, run_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {common._table('operation_events')} WHERE run_id=%s ORDER BY id", (run_id,))
        observed_1 = cur.fetchall()
    return observed_1


def retraction_class_and_new_failure_event_prevent_stale_manifest_apply_database_10(run, run_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""INSERT INTO {common._table("operation_events")}
            (event_uuid,task_id,run_id,source_system,source_id,event_type,stage,message,error_code)
            VALUES ('new-failure',%s,%s,'test','new-failure','stage.failed','twofa','新失败证据','mfa_verify_failed')""",
            (run["task_id"], run_id),
        )
