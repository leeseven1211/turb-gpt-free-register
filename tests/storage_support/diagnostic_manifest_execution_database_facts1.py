"""固定 SQL 场景，只回传已加载的观测值。"""

from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


def native_manifest_worker_and_ready_validation_work_without_legacy_sources_facts_2(ids):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT status,error_code,diagnostic_revision,diagnostic FROM {common._table('operation_runs')} WHERE id=%s",
            (int(ids[0]),),
        )
        target = cur.fetchone()
    return target


def preview_materializes_registration_request_unknown_and_manual_reconcile_facts_3(ids, job_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common._table('operation_runs')} SET diagnostic=NULL,diagnostic_revision=0 WHERE source_system='registration_jobs' AND source_id=%s RETURNING id",
            (str(job_id),),
        )
        ids.append(str(cur.fetchone()["id"]))
