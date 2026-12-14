"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import records
from core.storage.operations import bulk, bulk_common as common
from tests.storage_support.isolation import require_isolated


def projection_is_idempotent_and_round_retry_resets_current_database_6():
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id FROM {common.table('operation_batch_target_rounds')} ORDER BY id")
        targets = [x["id"] for x in cur.fetchall()]
        cur.execute(f"UPDATE {common.table('operation_runs')} SET status='failed',error_code='test_network_failed'")
        for target in targets:
            bulk.record_managed_change(conn, target)


def expired_lease_fences_stale_worker_database_4(selection):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common.table('operation_selections')} SET lease_until=now()-interval '1 second' WHERE id=%s",
            (selection["id"],),
        )


def frozen_plan_baseline_preserves_array_order_nulls_and_nested_json_types_database_3(account_id, payload):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""UPDATE {records._qualified(records.ACCOUNTS)} SET data=%s::jsonb,
          plan_check_status='success',plan_check_ok=true,plan_last_success_at='stored-success-time',plus_promo_kind='none'
          WHERE id=%s""", (common.dumps(payload), account_id))


def identity_preflight_crosses_chunks_and_preserves_complete_evidence_database_14(selected):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT * FROM {common.table('operation_selection_targets')} WHERE selection_id=%s ORDER BY ordinal",
            (selected["id"],),
        )
        persisted = cur.fetchall()
    return persisted


def control_lease_fences_old_worker_and_claim_checks_cancel_database_7(command):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common.table('operation_batch_control_commands')} SET lease_until=now()-interval '1 second' WHERE id=%s",
            (command["id"],),
        )


def statement_guard_replaces_legacy_row_guard_and_rolls_back_all_changed_members_database_13(selected):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {common.table('operation_selection_targets')} SET current_projection_revision=1 WHERE selection_id=%s",
                    (selected["id"],))


def new_retry_uses_root_task_when_last_owned_run_is_a_child_database_5(batch, parent, unique):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""INSERT INTO {common.table("operation_tasks")}
          (task_uuid,source_system,source_id,batch_id,task_type,target_type,account_id,requested_action)
          VALUES (%s,'bulk_test',%s,%s,'twofa_setup','account',%s,'twofa_setup') RETURNING id""",
            (unique, unique, batch["id"], parent["account_id"]),
        )
        child_task = cur.fetchone()["id"]
        cur.execute(
            f"""INSERT INTO {common.table("operation_runs")}
          (run_uuid,task_id,run_no,source_system,source_id,status,batch_id,account_id)
          VALUES (%s,%s,1,'bulk_test',%s,'failed',%s,%s) RETURNING id""",
            (unique, child_task, unique, batch["id"], parent["account_id"]),
        )
        child_run = cur.fetchone()["id"]
        bulk.inherit_managed_run(
            conn,
            child_run,
            source_run_id=parent["run_id"],
            parent_task_id=parent["task_id"],
            step_key="twofa_setup",
        )
        cur.execute(
            f"UPDATE {common.table('operation_runs')} SET status='failed',error_code='test_fail' WHERE id=%s",
            (parent["run_id"],),
        )
        bulk.record_managed_change(conn, parent["target_round_id"])
    return child_task


def projection_error_isolated_and_keeps_original_results_for_retry_database_13(first):
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""UPDATE {common.table("operation_projection_outbox")} event SET available_at=now()
          FROM {common.table("operation_batch_target_rounds")} target WHERE event.target_round_id=target.id AND target.batch_id=%s""",
            (first["id"],),
        )
