"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from contextlib import contextmanager
from unittest.mock import patch
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def recovery_keeps_live_owner_despite_stale_heartbeat_database_3():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('operation_execution_permits')} SET heartbeat_at=now()-interval '2 days'")


def old_recovery_does_not_replace_a_live_owner_database_6(run_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('operation_runs')} SET heartbeat_at=now()-interval '2 days' WHERE id=%s", (run_id,))


def delayed_runs_are_separate_from_ready_queue_and_unknown_types_are_visible_database_5(delayed, regular):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('operation_runs')} SET next_attempt_at=now()+interval '1 hour' WHERE id=ANY(%s)", ([delayed["run"]["id"], regular["run"]["id"]],))


@contextmanager
def synchronize_parent_reconciliation(barrier):
    require_isolated()
    from core.storage.operations import runtime
    original = runtime._reconcile_parent_task_cur
    def together(cursor, parent_task_id, **kwargs):
        barrier.wait(timeout=5)
        return original(cursor, parent_task_id, **kwargs)
    with patch.object(runtime, "_reconcile_parent_task_cur", together):
        yield
