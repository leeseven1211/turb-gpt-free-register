"""固定 SQL 的独立观测；断言与预期仍在账号测试。"""
from core.storage import postgres as pg
from tests.storage_support.isolation import require_isolated


def pending_survives_operation_history_deletion_observations_2(cp, fixture_owner):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"DELETE FROM {pg.qualified('operation_runs')} WHERE id=%s", (fixture_owner["operation_run_id"],))
        cur.execute(f"SELECT COUNT(*) FROM {pg.qualified('account_password_recoveries')} WHERE id=%s", (cp.recovery_id,))
        observed_1 = cur.fetchone()[0]
    return observed_1
