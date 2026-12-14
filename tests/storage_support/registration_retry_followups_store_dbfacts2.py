"""固定场景的数据准备与独立观测；不接收 SQL、表身份或连接。"""

from core.storage.registration import retry_followups as api
from unittest.mock import patch
from psycopg import Cursor
from core.storage import records
from core.storage.operations import store
from core.storage.operations.bulk_retry_tasks import lock_retry_parents_many
from tests.storage_support.isolation import require_isolated
from tests.storage_support import (
    registration_retry_followups_store_registrationretryfollowupsstoretests_cases3_observer8,
)


def facts_commit_only_selected_prepared_sources_and_keeps_stage_claims_for_winners_22(first, second):
    require_isolated()
    with store._connect() as conn:
        prepared = api.prepare_followups(conn, [first, second])
        replies = api.commit_followups(conn, prepared, winner_source_ids=[second.source["id"]])
    return replies


def facts_prepare_reuse_defers_missing_parent_and_registration_reference_repairs_to_commit_23(first):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {store._table('operation_tasks')} SET parent_task_id=NULL,root_task_id=id WHERE id=%s",
            (first["task_id"],),
        )


def facts_prepare_reuse_defers_missing_parent_and_registration_reference_repairs_to_commit_24(first, fresh):
    require_isolated()
    with store._connect() as conn:
        prepared = api.prepare_followups(conn, [fresh])
        observed_24_0 = prepared.replies[fresh.source["id"]]["reused"]
        with conn.cursor() as cur:
            cur.execute(
                f"SELECT parent_task_id FROM {store._table('operation_tasks')} WHERE id=%s", (first["task_id"],)
            )
            observed_24_1 = cur.fetchone()["parent_task_id"]
            cur.execute(f"SELECT data FROM {records._qualified(records.JOBS)} WHERE id=%s", (fresh.source["id"],))
            observed_24_2 = cur.fetchone()["data"].get("registration_account_task_id")
        replies = api.commit_followups(conn, prepared, winner_source_ids=[])
    return observed_24_0, observed_24_1, observed_24_2, replies


def facts_resolver_preserves_both_source_and_existing_setup_parent_contexts_26(actual_parent, first):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {store._table('operation_tasks')} SET parent_task_id=%s,root_task_id=%s WHERE id=%s",
            (actual_parent["id"], actual_parent["id"], first["task_id"]),
        )


def facts_resolver_preserves_both_source_and_existing_setup_parent_contexts_27(actual_parent, fresh, source_parent):
    require_isolated()
    with store._connect() as conn:
        contexts = api.resolve_followup_context_task_ids(conn, [fresh])

        observed_27_1 = contexts
        parents = lock_retry_parents_many(conn, [], additional_parent_task_ids=contexts)
        api.prelock_followup_sources(conn, [fresh])
        prepared = api.prepare_followups(conn, [fresh], locked_parent_contexts=parents)
    return (observed_27_1, prepared)


def facts__many_specs_29(count, source_ids):
    require_isolated()
    with records.transaction() as conn:
        for account_id in range(1, count + 1):
            if account_id >= 64:
                records.insert_row(
                    records.ACCOUNTS,
                    {
                        "id": account_id,
                        "email": f"followup-{account_id}@example.test",
                        "access_token": "private-at",
                        "status": "success",
                        "plan_check_status": "failed",
                    },
                    conn=conn,
                )
            source_ids.append(
                records.insert_row(
                    records.JOBS,
                    {
                        "email": f"followup-{account_id}@example.test",
                        "email_source": "outlook",
                        "account_id": account_id,
                        "status": "partial_success",
                        "job_type": "registration",
                    },
                    conn=conn,
                )
            )


def facts_commit_501_sources_bounds_each_write_payload_and_keeps_all_references_30(sizes, specs):
    require_isolated()
    with store._connect() as conn:
        prepared = api.prepare_followups(conn, specs)
        with registration_retry_followups_store_registrationretryfollowupsstoretests_cases3_observer8.observe_measured(
            sizes
        ):
            replies = api.commit_followups(conn, prepared, winner_source_ids=[spec.source["id"] for spec in specs])
    return replies
