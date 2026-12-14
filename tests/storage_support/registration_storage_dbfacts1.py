"""固定场景的数据准备与独立观测；不接收 SQL、表身份或连接。"""

import json
from core.storage import postgres as postgres_store
from tests.storage_support.isolation import require_isolated


def facts_submission_fence_preserves_unresolved_fact_beyond_history_window_1(attempt_id, historical):
    require_isolated()
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {postgres_store.qualified('registration_attempts')} SET private_context=%s::jsonb WHERE id=%s",
            (json.dumps({"submission_facts": historical}, ensure_ascii=False), attempt_id),
        )


def facts_explicit_resume_login_can_create_new_email_submission_after_unknown_2(attempt_id):
    require_isolated()
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {postgres_store.qualified('registration_attempts')} SET private_context = private_context || %s::jsonb WHERE id=%s",
            (
                json.dumps(
                    {
                        "submission_facts": [
                            {
                                "submission_id": "old",
                                "kind": "email",
                                "stage": "submit_email",
                                "phase": "unknown",
                                "endpoint_kind": "email_submit",
                            }
                        ]
                    }
                ),
                attempt_id,
            ),
        )


def facts_plain_registration_run_cannot_use_resume_kind_to_bypass_unknown_3(attempt_id):
    require_isolated()
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {postgres_store.qualified('registration_attempts')} SET private_context = private_context || %s::jsonb WHERE id=%s",
            (
                json.dumps(
                    {
                        "submission_facts": [
                            {
                                "submission_id": "old-plain",
                                "kind": "email",
                                "stage": "submit_email",
                                "phase": "unknown",
                                "endpoint_kind": "email_submit",
                            }
                        ]
                    }
                ),
                attempt_id,
            ),
        )


def facts_resume_run_cannot_repeat_unknown_otp_resend_within_same_run_4(attempt_id, run):
    require_isolated()
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {postgres_store.qualified('registration_attempts')} SET private_context = private_context || %s::jsonb WHERE id=%s",
            (
                json.dumps(
                    {
                        "submission_facts": [
                            {
                                "submission_id": "old-resend",
                                "kind": "resume_login",
                                "stage": "otp_resend",
                                "phase": "unknown",
                                "endpoint_kind": "otp_resend",
                                "run_id": int(run["id"]),
                            }
                        ]
                    }
                ),
                attempt_id,
            ),
        )


def facts_legacy_registered_checkpoint_is_mapped_and_audited_once_5(attempt_id):
    require_isolated()
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute(f"DELETE FROM {postgres_store.qualified('registration_schema_migrations')}")
        cur.execute(
            f"\n                UPDATE {postgres_store.qualified('registration_attempts')}\n                SET checkpoint='registered', remote_identity_state='verified',\n                    remote_account_state='created', local_account_state='saved',\n                    target_status='account_available', data='{{}}'::jsonb\n                WHERE id=%s\n                ",
            (attempt_id,),
        )


def facts_legacy_unknown_defaults_normalize_without_rewinding_checkpoint_6(advanced, pending):
    require_isolated()
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute(f"DELETE FROM {postgres_store.qualified('registration_schema_migrations')}")
        cur.execute(
            f"\n                UPDATE {postgres_store.qualified('registration_attempts')}\n                SET checkpoint='unknown', remote_identity_state='unknown',\n                    remote_account_state='unknown', local_account_state='missing',\n                    target_status='email_verification_pending', data='{{}}'::jsonb\n                WHERE id=%s\n                ",
            (int(pending["id"]),),
        )
        cur.execute(
            f"\n                UPDATE {postgres_store.qualified('registration_attempts')}\n                SET remote_identity_state='unknown', remote_account_state='unknown',\n                    local_account_state='missing'\n                WHERE id=%s\n                ",
            (int(advanced["id"]),),
        )


def facts_historical_child_jobs_get_unique_runs_and_stale_active_runs_reconcile_7(child_run):
    require_isolated()
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {postgres_store.qualified('registration_runs')} SET status='queued', completed_at=NULL WHERE id=%s",
            (int(child_run["id"]),),
        )
