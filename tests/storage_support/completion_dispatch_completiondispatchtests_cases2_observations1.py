"""固定 SQL 的独立观测；断言与预期仍在账号测试。"""
from core.storage import postgres as postgres_store
from tests.storage_support.isolation import require_isolated


def historical_incomplete_account_dispatches_refresh_child_with_real_storage_observations_32(queued):
    require_isolated()
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT status FROM {postgres_store.qualified('operation_task_dependencies')} "
            "WHERE parent_source_system=%s AND parent_source_id=%s",
            ("webui_runtime", str(queued["task_id"])),
        )
        observed_1 = cur.fetchone()[0]
    return observed_1
