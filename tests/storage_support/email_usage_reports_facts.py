"""固定领域的数据库准备与独立观测，仅供隔离测试。"""
from core.storage import postgres as postgres_store, records as record_store
from tests.storage_support.isolation import require_isolated



def expired_lease_is_recovered_and_stale_completion_is_fenced_fixture():
    require_isolated()
    with record_store.transaction() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres_store.qualified(record_store.EMAIL_USAGE_REPORTS.name)} SET lease_until = NOW() - INTERVAL '1 second'")
