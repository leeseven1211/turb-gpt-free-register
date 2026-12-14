"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import postgres as pg
from tests.storage_support.isolation import require_isolated


def batch_projection_repairs_finished_job_without_closing_new_retry_database_7(old_owner):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('operation_runs')} SET status='running', completed_at=NULL "
                    "WHERE id=%s", (old_owner["operation_run_id"],))


def batch_projection_does_not_assign_unlinked_historical_fact_database_2(fixture_attempt_id):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('registration_runs')} SET job_id=NULL "
                    "WHERE attempt_id=%s AND status='failed'", (fixture_attempt_id,))


def batch_projection_does_not_close_native_run_from_registration_history_database_2(fixture_owner):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('operation_runs')} SET source_system='native_operations' "
                    "WHERE id=%s", (fixture_owner["operation_run_id"],))
