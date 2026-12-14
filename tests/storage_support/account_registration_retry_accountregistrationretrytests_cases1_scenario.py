"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def job_account_link_can_resolve_attempt_without_attempt_account_link_database_3(attempt):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('registration_attempts')} SET account_id=NULL WHERE id=%s", (attempt,))
