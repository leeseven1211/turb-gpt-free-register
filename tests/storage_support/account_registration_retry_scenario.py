"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def _chain_database_3(account_id, attempt):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('registration_attempts')} SET account_id=%s, "
                    "checkpoint='password_confirmed', target_status='email_verification_pending' WHERE id=%s",
                    (account_id, attempt["id"]))
