"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""

from core.storage.operations import store as operation
from tests.storage_support.isolation import require_isolated


def global_recovery_promotes_pending_marker_before_producer_scan_database_6(run_id):
    require_isolated()
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {operation._table('operation_runs')} "
            "SET heartbeat_at=now() - interval '1 hour' WHERE id=%s",
            (run_id,),
        )
