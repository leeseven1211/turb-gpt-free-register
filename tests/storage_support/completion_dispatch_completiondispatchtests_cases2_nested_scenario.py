"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import postgres as postgres_store
from tests.storage_support.isolation import require_isolated


def historical_incomplete_account_dispatches_refresh_child_with_real_storage_database_25(queued):
    require_isolated()
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT child_source_system, child_source_id, status, payload "
            f"FROM {postgres_store.qualified('operation_task_dependencies')} "
            "WHERE parent_source_system=%s AND parent_source_id=%s",
            ("webui_runtime", str(queued["task_id"])),
        )
        dependencies = cur.fetchall()
    return dependencies
