"""固定 SQL 场景，只回传已加载的观测值。"""

from core.storage import postgres as pg, registration
from tests.storage_support.isolation import require_isolated


def successful_resume_attempt_times_and_projection_are_preserved_facts_1(ids, resume_job_id):
    require_isolated()
    with registration._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {pg.qualified('registration_attempts')} SET checkpoint='completed', terminal_at='2026-11-04T00:39:15+00:00' WHERE id=%s",
            (ids[1],),
        )
        cur.execute(
            f"SELECT * FROM {pg.qualified('operation_tasks')} WHERE source_system='registration_chains' AND source_id=%s",
            (f"{ids[0]}:registration_resume",),
        )
        successful_task = dict(cur.fetchone())
        cur.execute(
            f"SELECT * FROM {pg.qualified('operation_runs')} WHERE source_system='registration_jobs' AND source_id=%s",
            (str(resume_job_id),),
        )
        successful_run = dict(cur.fetchone())
    return successful_run, successful_task


def formal_correction_refreshes_saved_snapshot_and_audits_in_same_transaction_facts_2(after):
    from core.storage.operations import common

    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT before_diagnostic,after_diagnostic FROM {common._table('operation_diagnostic_revisions')} WHERE run_id=%s",
            (after["id"],),
        )
        (audit,) = cur.fetchall()
    return audit
