"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import postgres as pg
from tests.storage_support.isolation import require_isolated


def replaced_attempt_execution_cannot_access_checkpoint_database_2(fixture_attempt_id):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('registration_attempts')} SET active_execution_id='replacement' WHERE id=%s",
                    (fixture_attempt_id,))


def wrong_master_key_and_ciphertext_fail_without_exposing_credentials_database_3(cp):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('account_password_recoveries')} SET credential_ciphertext='broken' WHERE id=%s", (cp.recovery_id,))


def new_manual_execution_can_take_over_expired_lease_candidate_database_3(old):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('operation_runs')} SET status='interrupted' WHERE id=%s", (old["operation_run_id"],))
        cur.execute(f"UPDATE {pg.qualified('account_operation_leases')} SET expires_at=now()-interval '1 second'")
