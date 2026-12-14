"""固定 SQL 场景，只回传已加载的观测值。"""

from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


def legacy_registration_source_change_keeps_snapshot_until_explicit_maintenance_facts_1(job_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT id FROM {common._table('operation_runs')} WHERE source_system='registration_jobs' AND source_id=%s",
            (str(job_id),),
        )
        run_id = cur.fetchone()["id"]
        cur.execute(
            f"UPDATE {common._table('operation_runs')} SET diagnostic=NULL,diagnostic_revision=0 WHERE id=%s", (run_id,)
        )
    return run_id
