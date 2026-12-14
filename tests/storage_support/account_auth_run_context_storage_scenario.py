"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import records as rs
from tests.storage_support.isolation import require_isolated


def context_read_requires_audit_and_audit_contains_no_raw_values_database_6(context_id, fixture_schema):
    require_isolated(fixture_schema)
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT actor, purpose, scope FROM \"{fixture_schema}\".\"account_auth_context_access_audits\" "
            "WHERE context_id = %s",
            (context_id,),
        )
        audit = cur.fetchone()
    return audit
