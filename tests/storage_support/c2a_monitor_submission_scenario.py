"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""

from psycopg.rows import dict_row
from core.integrations.c2a import monitor
from core.storage import postgres, records
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


def partial_task_write_failure_rolls_back_whole_admission_wave_database_11(
    event_failure, fixturebackend, fixturesummary, submissions
):
    require_isolated()
    counts = []
    with postgres.connect(row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""UPDATE {records._qualified(records.ACCOUNTS)} SET data=data || '{{"caller_sentinel":true}}'::jsonb WHERE id=%s""",
                (submissions[0][1]["id"],),
            )
        with common.settlement_scope(None, conn=conn), event_failure.patch():
            monitor._submit_uploads(
                fixturebackend, submissions, fixturesummary(), 1001, lambda: None
            )
        with conn.cursor() as cur:
            for table in ("operation_tasks", "operation_runs", "operation_events"):
                cur.execute(f"SELECT count(*) AS n FROM {common._table(table)}")
                counts.append(cur.fetchone()["n"])
            cur.execute(
                f"SELECT data->'caller_sentinel' AS value FROM {records._qualified(records.ACCOUNTS)} WHERE id=%s",
                (submissions[0][1]["id"],),
            )
            sentinel = cur.fetchone()["value"]
    return counts, sentinel
