"""固定领域的数据库准备与独立观测，仅供隔离测试。"""
from core.storage import postgres
from tests.storage_support.isolation import require_isolated



def task_center_retry_preserves_selected_generic_job_with_duplicate_target_fixture(previous):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('sub2api_sync_jobs')} SET remote_account_id=41 WHERE id=%s",
                    (previous["id"],))
