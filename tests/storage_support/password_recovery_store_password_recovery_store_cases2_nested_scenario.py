"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import postgres as pg
from tests.storage_support.isolation import require_isolated


def registration_task_nullable_account_uses_exact_job_attempt_mapping_database_3(fixture_owner):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('operation_tasks')} SET account_id=NULL WHERE id=(SELECT task_id FROM {pg.qualified('operation_runs')} WHERE id=%s)",
                    (fixture_owner["operation_run_id"],))
