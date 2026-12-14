"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import records as rs
from tests.storage_support.isolation import require_isolated


def expired_context_cleanup_is_bounded_and_keeps_live_context_database_13(expired, fixture_schema):
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE \"{fixture_schema}\".\"account_auth_run_contexts\" "
            "SET expires_at = now() - interval '1 minute' WHERE id = %s",
            (expired,),
        )
