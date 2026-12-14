"""固定场景的数据准备与独立观测；不接收 SQL、表身份或连接。"""

from core.storage.operations import store
from tests.storage_support.isolation import require_isolated


def facts_interrupted_reused_child_updates_waiting_parent_on_startup_1(queued):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {store._table('operation_runs')}\n                SET status='running',heartbeat_at=now()-interval '1 hour' WHERE id=%s",
            (queued["run_id"],),
        )
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='running' WHERE id=%s", (queued["task_id"],))
