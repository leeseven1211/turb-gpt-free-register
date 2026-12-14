"""固定 SQL 的独立观测；断言与预期仍在账号测试。"""
from core.storage import postgres as postgres_store
from tests.storage_support.isolation import require_isolated


def coordinator_dispatches_setup_child_with_real_storage_observations_39(queued):
    require_isolated()
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT status FROM {postgres_store.qualified('operation_task_dependencies')} "
            "WHERE parent_source_system=%s AND parent_source_id=%s",
            ("webui_runtime", str(queued["task_id"])),
        )
        observed_1 = cur.fetchone()[0]
    return observed_1


def registration_starting_during_refresh_handoff_requeues_parent_observations_9(queued):
    require_isolated()
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT COUNT(*) FROM {postgres_store.qualified('operation_task_dependencies')} "
            "WHERE parent_source_system=%s AND parent_source_id=%s",
            ("webui_runtime", str(queued["task_id"])),
        )
        observed_1 = cur.fetchone()[0]
    return observed_1


def setup_child_finishing_before_handoff_still_wakes_parent_observations_8(parent):
    require_isolated()
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT status FROM {postgres_store.qualified('operation_task_dependencies')} "
            "WHERE parent_source_system=%s AND parent_source_id=%s",
            ("webui_runtime", str(parent["task_id"])),
        )
        observed_1 = cur.fetchone()[0]
    return observed_1
