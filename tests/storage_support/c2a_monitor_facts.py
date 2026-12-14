"""固定领域的数据库准备与独立观测，仅供隔离测试。"""
from core.storage import postgres
from tests.storage_support.isolation import require_isolated



def _assert_scan_recovers_expired_refresh_selection_fixture(old_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('operation_selections')} "
                    "SET expires_at=now()-interval '1 second' WHERE id=%s", (old_id,))
