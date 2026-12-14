"""固定 SQL 场景，只回传已加载的观测值。"""

import json
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


def rule_input_change_conflicts_without_changing_applied_snapshot_on_read_facts_1(field, run_id, value):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common._table('operation_runs')} SET result_summary=jsonb_set(result_summary,%s,%s::jsonb) WHERE id=%s",
            ([field], json.dumps(value), run_id),
        )


def undo_skips_original_snapshot_after_source_or_scope_changes_facts_2(applied, changed, run_id):
    from core.storage.operations.diagnostic_undo import undo_diagnostic_correction_cur

    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        if changed == "source":
            cur.execute(
                f"UPDATE {common._table('operation_runs')} SET error_message='结果已经更正' WHERE id=%s", (run_id,)
            )
        else:
            cur.execute(
                f"UPDATE {common._table('operation_tasks')} SET task_type='password_setup' WHERE id=(SELECT task_id FROM {common._table('operation_runs')} WHERE id=%s)",
                (run_id,),
            )
        cur.execute(
            f"SELECT diagnostic,diagnostic_revision,diagnostic_updated_at FROM {common._table('operation_runs')} WHERE id=%s",
            (run_id,),
        )
        before = dict(cur.fetchone())
        undone = undo_diagnostic_correction_cur(
            cur, run_id=run_id, target_audit_id=applied["audit_id"], change_key=f"undo-after-{changed}"
        )
        observed_1 = undone["status"]
        cur.execute(
            f"SELECT diagnostic,diagnostic_revision,diagnostic_updated_at FROM {common._table('operation_runs')} WHERE id=%s",
            (run_id,),
        )
        observed_2 = dict(cur.fetchone())
        observed_3 = before
        cur.execute(
            f"SELECT count(*) AS n FROM {common._table('operation_diagnostic_revisions')} WHERE run_id=%s", (run_id,)
        )
        observed_4 = cur.fetchone()["n"]
    return observed_1, observed_2, observed_3, observed_4


def undo_skips_original_snapshot_when_its_evidence_changes_facts_3(run_id, timing):
    from core.storage.operations import diagnostic_revisions as revisions
    from core.storage.operations.diagnostic_undo import undo_diagnostic_correction_cur

    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO {common._table('operation_events')}\n        (event_uuid,task_id,run_id,source_system,source_id,event_type,stage,message,error_code)\n        SELECT %s,task_id,id,'test',%s,'stage.failed','twofa','已采用的失败证据','internal.storage'\n        FROM {common._table('operation_runs')} WHERE id=%s RETURNING id",
            (f"original-evidence-{run_id}", f"original-evidence-{run_id}", run_id),
        )
        event_id = str(cur.fetchone()["id"])
        original = revisions.prepare_diagnostic_proposal_cur(
            cur,
            run_id=run_id,
            observation={
                "primary": {
                    "reason_code": "internal.storage",
                    "evidence": {"source": "failure_event", "refs": [{"kind": "event", "event_id": event_id}]},
                }
            },
            rule_id="original_event",
            reason="保存带事件依据的原始诊断",
        )
        observed_1 = len(original["after_diagnostic"]["basis"]["evidence_tokens"])
        revisions.apply_diagnostic_correction_cur(cur, proposal=original, change_key=f"original-{run_id}")
        replacement = revisions.prepare_diagnostic_proposal_cur(
            cur,
            run_id=run_id,
            observation={"primary": {"reason_code": "external.network"}},
            rule_id="replace_event",
            reason="显式更正诊断",
        )
        applied = revisions.apply_diagnostic_correction_cur(
            cur, proposal=replacement, change_key=f"replacement-{run_id}"
        )
        if timing == "after_preview":
            restore = revisions.prepare_diagnostic_restore_cur(cur, run_id=run_id, target_audit_id=applied["audit_id"])
        cur.execute(
            f"UPDATE {common._table('operation_events')} SET message='原证据已更正' WHERE id=%s", (int(event_id),)
        )
        if timing == "before_preview":
            undone = undo_diagnostic_correction_cur(
                cur, run_id=run_id, target_audit_id=applied["audit_id"], change_key=f"undo-{run_id}"
            )
        else:
            undone = revisions.apply_diagnostic_correction_cur(cur, proposal=restore, change_key=f"undo-{run_id}")
        observed_2 = undone["status"]
        cur.execute(
            f"SELECT diagnostic,diagnostic_revision FROM {common._table('operation_runs')} WHERE id=%s", (run_id,)
        )
        saved = cur.fetchone()
        observed_3 = saved["diagnostic"]
        observed_4 = replacement["after_diagnostic"]
        observed_5 = saved["diagnostic_revision"]
        cur.execute(
            f"SELECT count(*) AS n FROM {common._table('operation_diagnostic_revisions')} WHERE run_id=%s", (run_id,)
        )
        observed_6 = cur.fetchone()["n"]
    return observed_1, observed_2, observed_3, observed_4, observed_5, observed_6


def nested_pending_scope_and_relation_changes_conflict_before_apply_facts_4(run_id, summary):
    from core.storage.operations.diagnostic_maintenance import read_run_cur

    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common._table('operation_runs')} SET result_summary=%s::jsonb WHERE id=%s",
            (json.dumps(summary), run_id),
        )
        current = read_run_cur(cur, run_id)
    return current


def pending_preview_bulk_correction_and_bulk_undo_keep_original_facts_facts_5(run_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id FROM {common._table('operation_diagnostic_revisions')} WHERE run_id=%s", (run_id,))
        audit_id = cur.fetchone()["id"]
    return audit_id


def retraction_class_and_new_failure_event_prevent_stale_manifest_apply_facts_6(run, run_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common._table('operation_runs')} SET error_code=NULL,error_message='',result_summary='{{}}' WHERE id=%s",
            (run_id,),
        )
        cur.execute(
            f"INSERT INTO {common._table('operation_events')}\n        (event_uuid,task_id,run_id,source_system,source_id,event_type,stage,message)\n        VALUES ('success-evidence',%s,%s,'test','success-evidence','stage.success','network','线路已分配') RETURNING id",
            (run["task_id"], run_id),
        )
        event_id = cur.fetchone()["id"]
        cur.execute(
            f"UPDATE {common._table('operation_runs')} SET data=jsonb_set(data,'{{failure_event_id}}',%s::jsonb) WHERE id=%s",
            (str(event_id), run_id),
        )
