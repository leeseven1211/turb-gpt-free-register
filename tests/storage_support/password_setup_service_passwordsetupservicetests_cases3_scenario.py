"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import postgres as pg
from tests.storage_support.isolation import require_isolated


def stale_database_1(fixture_owner):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('operation_runs')} SET execution_id='replacement' WHERE id=%s",
                    (fixture_owner["operation_run_id"],))
