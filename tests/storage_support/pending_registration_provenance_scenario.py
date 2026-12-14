"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import postgres as pg
from tests.storage_support.isolation import require_isolated


def resume_and_existing_completed_accounts_are_not_attributed_database_3(run_id):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('registration_runs')} SET action_type='registration' WHERE id=%s",
                    (run_id,))


def conflicting_attempt_driver_is_not_hidden_by_matching_job_driver_database_1(attempt_id):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('registration_attempts')} SET driver='sentinel_rs' WHERE id=%s",
                    (attempt_id,))


def malformed_existing_driver_is_preserved_and_malformed_source_rejected_database_7(attempt_id):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('registration_attempts')} SET driver='protocol_oss_2' WHERE id=%s",
                    (attempt_id,))


def stale_execution_and_wrong_account_binding_are_rejected_database_2(attempt_id):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('registration_attempts')} SET account_id=NULL WHERE id=%s",
                    (attempt_id,))


def resume_and_existing_completed_accounts_are_not_attributed_database_1(run_id):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('registration_runs')} SET action_type='registration_resume' WHERE id=%s",
                    (run_id,))
