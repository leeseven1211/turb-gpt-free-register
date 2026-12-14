"""固定领域的数据库准备与独立观测，仅供隔离测试。"""
from core.storage import postgres
from tests.storage_support.isolation import require_isolated



def explicit_pending_drains_with_global_switches_off_without_repeating_failure_fixture():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('sub2api_sync_jobs')} SET next_attempt_at=now()")
