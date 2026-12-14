"""固定 SQL 的独立观测；断言与预期仍在账号测试。"""
from core.storage import postgres as postgres_store
from tests.storage_support.isolation import require_isolated


def coordinator_dispatches_setup_child_with_real_storage_observations_25(queued):
    require_isolated()
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT child_source_system, child_source_id, status, payload "
            f"FROM {postgres_store.qualified('operation_task_dependencies')} "
            "WHERE parent_source_system=%s AND parent_source_id=%s",
            ("webui_runtime", str(queued["task_id"])),
        )
        dependencies = cur.fetchall()
        cur.execute(
            f"SELECT COUNT(*) FROM {postgres_store.qualified('account_operation_leases')} "
            "WHERE run_id=%s",
            (int(queued["run_id"]),),
        )
        observed_1 = cur.fetchone()[0]
    return observed_1, dependencies
