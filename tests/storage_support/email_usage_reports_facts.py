"""固定领域的数据库准备与独立观测，仅供隔离测试。"""
from core.storage import postgres as postgres_store, records as record_store
from tests.storage_support.isolation import require_isolated



def expired_lease_is_recovered_and_stale_completion_is_fenced_fixture():
    require_isolated()
    with record_store.transaction() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres_store.qualified(record_store.EMAIL_USAGE_REPORTS.name)} SET lease_until = NOW() - INTERVAL '1 second'")


def enqueue_then_abort(address, row):
    require_isolated()
    from core.email.email_butler import usage_reports
    with record_store.transaction() as conn, conn.cursor() as cursor:
        usage_reports.enqueue(address, status="used", source="icloud_hide", row=row, cursor=cursor)
        raise RuntimeError("rollback fixture")


def enqueue_pending_success(address, row, success_ready, commit_success, assert_committed):
    require_isolated()
    from core.email.email_butler import usage_reports
    with record_store.transaction() as conn, conn.cursor() as cur:
        usage_reports.enqueue(address, source="icloud_hide", status="used", row=row, cursor=cur)
        success_ready.set()
        assert_committed(commit_success.wait(10))
