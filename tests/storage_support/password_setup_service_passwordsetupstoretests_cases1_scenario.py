"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
import json
from core.storage import postgres as pg
from tests.storage_support.isolation import require_isolated


def legacy_add_candidate_resumes_without_changing_its_password_database_3(cp):
    from core.storage.accounts import password_recovery as store
    cipher, _ = store._cipher()
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT credential_ciphertext FROM {pg.qualified('account_password_recoveries')} WHERE id=%s",
                    (cp.recovery_id,))
        payload = json.loads(cipher.decrypt(cur.fetchone()[0].encode()))
        payload.pop("intent")
        cur.execute(f"UPDATE {pg.qualified('account_password_recoveries')} SET credential_ciphertext=%s WHERE id=%s",
                    (cipher.encrypt(json.dumps(payload).encode()).decode(), cp.recovery_id))


def session_write_checks_current_execution_and_preserves_candidate_database_4(fixture_owner):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('operation_runs')} SET execution_id='replacement' WHERE id=%s",
                    (fixture_owner["operation_run_id"],))
