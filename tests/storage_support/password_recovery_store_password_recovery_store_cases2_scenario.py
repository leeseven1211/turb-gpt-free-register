"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import postgres as pg
from tests.storage_support.isolation import require_isolated


def wrong_email_execution_mapping_and_version_are_rejected_database_4(fixture_owner):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('operation_runs')} SET source_id='999999' WHERE id=%s", (fixture_owner["operation_run_id"],))


def resume_takes_over_finished_execution_and_rejects_old_worker_database_5(old_owner):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        for table, identifier in (("registration_runs", old_owner["registration_run_id"]), ("operation_runs", old_owner["operation_run_id"])):
            cur.execute(f"UPDATE {pg.qualified(table)} SET status='interrupted' WHERE id=%s", (identifier,))


def manual_requires_current_account_lease_database_4():
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('account_operation_leases')} SET expires_at=now()-interval '1 second'")


def confirm_accepts_attempt_already_applied_candidate_database_2(fixture_attempt_id):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('registration_attempts')} SET private_context=jsonb_set(private_context,'{{password}}','\"New-login-2\"'::jsonb) WHERE id=%s", (fixture_attempt_id,))


def registration_task_nullable_account_uses_exact_job_attempt_mapping_database_4(fixture_owner):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('operation_tasks')} SET account_id=999999 WHERE id=(SELECT task_id FROM {pg.qualified('operation_runs')} WHERE id=%s)",
                    (fixture_owner["operation_run_id"],))


def attempt_password_conflict_rolls_back_account_and_recovery_database_2(fixture_attempt_id):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('registration_attempts')} SET private_context=jsonb_set(private_context,'{{password}}','\"Other-password-3\"'::jsonb) WHERE id=%s", (fixture_attempt_id,))


def manual_prepare_checks_original_attempt_before_generating_candidate_database_2(fixture_attempt_id):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('registration_attempts')} SET private_context=jsonb_set(private_context,'{{password}}','\"Other-password-3\"'::jsonb) WHERE id=%s", (fixture_attempt_id,))


def registration_job_replaced_execution_cannot_access_checkpoint_database_2(fixture_owner):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('registration_jobs')} SET execution_id='replacement' WHERE id=(SELECT job_id FROM {pg.qualified('registration_runs')} WHERE id=%s)",
                    (fixture_owner["registration_run_id"],))
