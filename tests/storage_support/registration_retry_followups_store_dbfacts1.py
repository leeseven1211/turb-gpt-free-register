"""固定场景的数据准备与独立观测；不接收 SQL、表身份或连接。"""

from core.storage.registration import retry_followups as api
from unittest.mock import patch
from psycopg import Cursor
from core.storage import records, registration
from core.storage.operations import store
from core.storage.operations.bulk_retry_tasks import lock_retry_parents_many
from tests.storage_support.isolation import require_isolated
from tests.storage_support import (
    registration_retry_followups_store_registrationretryfollowupsstoretests_cases2_observer12,
)
from tests.storage_support import registration_retry_followups_store_observer14


def facts_source_1(parent):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {store._table('operation_tasks')} SET status='partial_success' WHERE id=%s", (parent["id"],)
        )
        cur.execute(
            f"UPDATE {store._table('operation_runs')} SET status='partial_success' WHERE id=%s", (parent["run"]["id"],)
        )


def facts_setup_reuses_compatible_active_run_then_appends_to_the_same_terminal_task_3(first):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""UPDATE {store._table("operation_runs")} SET status='failed',\n                data=data || '{{"prior_only":"kept","remote_intent":{{"kind":"remote_write"}},\n                                  "remote_receipt":{{"outcome":"unknown"}}}}'::jsonb WHERE id=%s""",
            (first["run_id"],),
        )
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='failed' WHERE id=%s", (first["task_id"],))


def facts_reused_setup_without_parent_repairs_its_link_and_waiting_parent_4(first):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {store._table('operation_tasks')} SET parent_task_id=NULL,root_task_id=id WHERE id=%s",
            (first["task_id"],),
        )


def facts_terminal_setup_task_deactivation_still_blocks_appending_a_new_run_5(first):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {store._table('operation_tasks')} SET status='failed',target_status='account_deactivated' WHERE id=%s",
            (first["task_id"],),
        )
        cur.execute(f"UPDATE {store._table('operation_runs')} SET status='failed' WHERE id=%s", (first["run_id"],))


def facts_fresh_followup_keeps_the_existing_waiting_coordinator_admission_policy_6(coordinator):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {store._table('operation_runs')} SET status='waiting' WHERE id=%s", (coordinator["run"]["id"],)
        )
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='waiting' WHERE id=%s", (coordinator["id"],))


def facts_stopping_setup_is_busy_and_cannot_be_reported_as_a_reused_run_7(first):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='stopping' WHERE id=%s", (first["task_id"],))
        cur.execute(f"UPDATE {store._table('operation_runs')} SET status='stopping' WHERE id=%s", (first["run_id"],))


def facts_active_setup_run_is_reused_when_its_task_projection_has_not_caught_up_8(first):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='failed' WHERE id=%s", (first["task_id"],))


def facts_older_waiting_run_remains_current_when_a_later_historical_run_failed_9(first):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_runs')} SET status='waiting' WHERE id=%s", (first["run_id"],))
        cur.execute(
            f"INSERT INTO {store._table('operation_runs')}\n                (run_uuid,task_id,run_no,source_system,source_id,status,account_id,resource_family,data)\n                SELECT 'synthetic-later-failed',task_id,2,source_system,'synthetic-later-failed',\n                    'failed',account_id,resource_family,data\n                FROM {store._table('operation_runs')} WHERE id=%s RETURNING id",
            (first["run_id"],),
        )
        later = cur.fetchone()["id"]
        cur.execute(
            f"UPDATE {store._table('operation_tasks')} SET status='failed',last_run_id=%s WHERE id=%s",
            (later, first["task_id"]),
        )


def facts_linked_attempt_deactivated_after_planning_never_creates_postprocessing_10(attempt):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {registration._table('registration_attempts')} SET target_status='deactivated',account_id=1 WHERE id=%s",
            (attempt["id"],),
        )


def facts_linked_attempt_and_root_snapshots_are_rechecked_under_the_collection_lock_11(attempt):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {registration._table('registration_attempts')} SET account_id=1 WHERE id=%s", (attempt["id"],)
        )


def facts_legacy_child_without_attempt_retains_the_linked_root_dispatch_policy_12(attempt, reply):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='failed' WHERE id=%s", (reply["task_id"],))
        cur.execute(f"UPDATE {store._table('operation_runs')} SET status='failed' WHERE id=%s", (reply["run_id"],))
        cur.execute(
            f"UPDATE {registration._table('registration_attempts')} SET target_status='deactivated' WHERE id=%s",
            (attempt["id"],),
        )


def facts_caller_catching_a_python_error_cannot_commit_half_a_followup_collection_14(spec):
    require_isolated()
    with store._connect() as conn:
        records.patch_row(records.ACCOUNTS, 2, {"note": "caller transaction survives"}, conn=conn)
        with registration_retry_followups_store_registrationretryfollowupsstoretests_cases2_observer12.observe_fail_event():
            try:
                api.admit([spec], conn=conn)
            except RuntimeError:
                pass


def facts_existing_task_locked_by_single_retry_returns_busy_without_lock_inversion_15(first):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='failed' WHERE id=%s", (first["task_id"],))
        cur.execute(f"UPDATE {store._table('operation_runs')} SET status='failed' WHERE id=%s", (first["run_id"],))


def facts_existing_task_locked_by_single_retry_returns_busy_without_lock_inversion_16(first, release_task, task_locked):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id FROM {store._table('operation_tasks')} WHERE id=%s FOR UPDATE", (first["task_id"],))
        task_locked.set()
        if not release_task.wait(10):
            raise RuntimeError("single retry lock wait expired")


def facts_existing_task_locked_by_single_retry_returns_busy_without_lock_inversion_17(fresh, spec):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute("SET LOCAL lock_timeout='200ms'")
        reply = api.admit([fresh], conn=conn)[spec.source["id"]]
    return reply


def facts__parent_transition_avoids_lock_inversion_18(different_existing_parent, first, parent):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='failed' WHERE id=%s", (first["task_id"],))
        cur.execute(f"UPDATE {store._table('operation_runs')} SET status='failed' WHERE id=%s", (first["run_id"],))
        if different_existing_parent:
            cur.execute(
                f"UPDATE {store._table('operation_tasks')} SET parent_task_id=%s,root_task_id=%s WHERE id=%s",
                (parent["id"], parent["id"], first["task_id"]),
            )


def facts__parent_transition_avoids_lock_inversion_19(parent, parent_locked, request_account):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute("SET LOCAL lock_timeout='2s'")
        cur.execute(f"SELECT id FROM {store._table('operation_runs')} WHERE id=%s FOR UPDATE", (parent["last_run_id"],))
        parent_locked.set()
        if not request_account.wait(5):
            raise RuntimeError("followup did not reach parent locks")
        cur.execute(f"SELECT id FROM {records._qualified(records.ACCOUNTS)} WHERE id=1 FOR UPDATE")


def facts__parent_transition_avoids_lock_inversion_20(fresh, parent, request_account):
    require_isolated()
    with (
        registration_retry_followups_store_observer14.observe_observed(parent, request_account),
        store._connect() as conn,
        conn.cursor() as cur,
    ):
        cur.execute("SET LOCAL lock_timeout='2s'")
        replies = api.admit([fresh], conn=conn)
    return replies


def facts_prepare_qualifies_all_sources_without_reserving_or_writing_a_followup_21(specs):
    require_isolated()
    with store._connect() as conn:
        contexts = api.resolve_followup_context_task_ids(conn, specs)
        from core.storage.operations.bulk_retry_tasks import lock_retry_parents_many

        parents = lock_retry_parents_many(conn, [], additional_parent_task_ids=contexts)
        prepared = api.prepare_followups(conn, specs, locked_parent_contexts=parents)

        observed_21_1 = [row["source_job_id"] for row in prepared.rows]
        observed_21_2 = all((row["resource_family"] == "openai_interactive" for row in prepared.rows))

        observed_21_4 = prepared.replies
    return (observed_21_1, observed_21_2, observed_21_4)
