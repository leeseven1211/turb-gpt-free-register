"""固定场景的数据准备与独立观测；不接收 SQL、表身份或连接。"""

from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def facts_bulk_delete_uses_deleted_rows_for_artifacts_and_keeps_running_job_1(attempt):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""INSERT INTO {postgres.qualified("registration_runs")}\n                    (run_uuid, attempt_id, run_no, status, result_summary)\n                    VALUES ('historical-sibling', %s, 2, 'failed', '{{"outcome":"request_unknown"}}')""",
            (attempt["id"],),
        )
