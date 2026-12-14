"""固定 SQL 场景，只回传已加载的观测值。"""

import json
from copy import deepcopy
from core.storage.operations import common
from core.operations.diagnostics.correction_rules import propose_historical_correction
from core.storage.operations.diagnostic_maintenance import read_run_cur
from core.storage.operations import diagnostic_revisions
from core.storage.operations.diagnostic_undo import undo_diagnostic_correction_cur
from tests.storage_support.isolation import require_isolated


def proposal_facts_1(run_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        run = read_run_cur(cur, run_id)
        rule = propose_historical_correction(run, [])
        return diagnostic_revisions.prepare_diagnostic_proposal_cur(
            cur, run_id=run_id, observation=rule["diagnostic"], rule_id=rule["rule_id"], reason=rule["reason"]
        )


def apply_facts_2(key, proposal):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        return diagnostic_revisions.apply_diagnostic_correction_cur(cur, proposal=proposal, change_key=key)


def undo_adds_revision_and_preserves_every_original_business_field_facts_3(applied, run_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        undone = undo_diagnostic_correction_cur(
            cur, run_id=run_id, target_audit_id=applied["audit_id"], change_key="undo"
        )
    return undone


def undo_skips_after_later_revision_without_rewriting_events_facts_4(run_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        replacement = diagnostic_revisions.prepare_diagnostic_proposal_cur(
            cur,
            run_id=run_id,
            observation={"primary": {"reason_code": "external.network"}},
            rule_id="test_later",
            reason="后续修订",
        )
    return replacement


def nested_pending_scope_and_relation_changes_conflict_before_apply_facts_5(run_id, summary):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common._table('operation_runs')} SET error_message='',result_summary=%s::jsonb WHERE id=%s",
            (json.dumps(summary), run_id),
        )


def pending_preview_bulk_correction_and_bulk_undo_keep_original_facts_facts_6(run_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {common._table('operation_events')} WHERE run_id=%s ORDER BY id", (run_id,))
        original_events = deepcopy(cur.fetchall())
    return original_events


def undo_restores_exact_existing_diagnostic_and_outer_rollback_is_atomic_facts_7(applied, run_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        undone = undo_diagnostic_correction_cur(
            cur, run_id=run_id, target_audit_id=applied["audit_id"], change_key="undo-existing"
        )
    return undone
