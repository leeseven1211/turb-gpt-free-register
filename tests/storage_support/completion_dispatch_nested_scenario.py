"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import postgres as postgres_store
from tests.storage_support.isolation import require_isolated


def _complete_setup_behind_native_blocker_database_32(parent):
    require_isolated()
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT child_source_system, child_source_id, status, payload "
            f"FROM {postgres_store.qualified('operation_task_dependencies')} "
            "WHERE parent_source_system='webui_runtime' AND parent_source_id=%s",
            (str(parent["task_id"]),),
        )
        edges = cur.fetchall()
    return edges
