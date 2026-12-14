"""固定 SQL 的独立观测；断言与预期仍在账号测试。"""
from core.storage import postgres as postgres_store
from tests.storage_support.isolation import require_isolated


def _complete_setup_behind_native_blocker_observations_69(account_id):
    require_isolated()
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT COUNT(*) FROM {postgres_store.qualified('operation_tasks')} "
            "WHERE account_id=%s AND task_type='account_setup_retry'",
            (account_id,),
        )
        observed_1 = cur.fetchone()[0]
    return observed_1
