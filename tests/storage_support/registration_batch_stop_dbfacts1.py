"""固定场景的数据准备与独立观测；不接收 SQL、表身份或连接。"""

from core.registration import service
from core.storage import postgres, records
from core.storage.operations import store
from core.storage import records
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


def facts_orphan_stop_keeps_immediate_actions_and_error_projection_1(job):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT task.next_actions,task.error_category,task.error_code,\n                run.error_category AS run_category,run.error_code AS run_code,run.diagnostic,run.diagnostic_revision\n                FROM {store._table('operation_tasks')} task\n                JOIN {store._table('operation_runs')} run ON task.last_run_id=run.id\n                WHERE run.source_system='registration_jobs' AND run.source_id=%s",
            (str(job["id"]),),
        )
        row = cur.fetchone()
    return row


def facts_stop_only_closes_registration_runs_owned_by_changed_orphan_jobs_2(mismatched, other):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {postgres.qualified('registration_runs')}\n                SET attempt_id=%s,run_no=2 WHERE job_id=%s",
            (other["attempt_id"], mismatched["id"]),
        )


def facts_split_worker_permit_keeps_running_run_until_worker_finishes_3(execution_id, generation, index, job, released):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO {postgres.qualified('operation_execution_permits')}\n                        (permit_id,execution_key,execution_id,run_id,task_type,owner,state,heartbeat_at,released_at)\n                        VALUES (%s,%s,%s,NULL,'registration_protocol','{{}}'::jsonb,'running',\n                                now()-interval '1 day',%s::timestamptz)",
            (
                f"split-permit-{index}",
                f"registration_job:{job['id']}",
                execution_id if generation == "same" else f"other-generation-{index}",
                service._now_iso() if released else None,
            ),
        )


def facts_orphan_registration_run_closes_use_bounded_statements_4(job_ids):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT count(*) FROM {postgres.qualified('registration_runs')}\n                WHERE job_id=ANY(%s) AND status='queued'",
            (job_ids,),
        )

        observed_4_1 = cur.fetchone()[0]
        cur.execute(
            f"SELECT count(*) FROM {records._qualified(records.JOBS)}\n                WHERE id=ANY(%s) AND status='running'",
            (job_ids,),
        )

        observed_4_3 = cur.fetchone()[0]
    return (observed_4_1, observed_4_3)


def facts_orphan_registration_run_closes_use_bounded_statements_5(job_ids):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT count(*) FROM {postgres.qualified('registration_runs')}\n                WHERE job_id=ANY(%s) AND status='stopped'",
            (job_ids,),
        )

        observed_5_1 = cur.fetchone()[0]
    return observed_5_1


def facts_stopping_legacy_unprojected_jobs_creates_the_original_task_run_mapping_6(source_id):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT message,detail FROM {store._table('operation_events')}\n                    WHERE source_system='registration_progress' AND source_id=%s",
            (f"{source_id}:stage:network",),
        )
        event = cur.fetchone()
    return event


def facts_missing_stop_projection_rolls_back_with_the_status_update_7():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) AS n FROM {common._table('operation_tasks')}")

        observed_7_1 = cur.fetchone()["n"]
    return observed_7_1


def facts_501_unprojected_same_root_jobs_use_bounded_payloads_and_monotonic_runs_8(root, root_id):
    require_isolated()
    with records.transaction() as conn, conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO {records._qualified(records.JOBS)} (email,job_uuid,status,batch_id,\n                    root_job_id,parent_job_id,data,created_at,updated_at)\n                SELECT %s,'large-stop-' || n,'running','large-unprojected',%s,%s,\n                    jsonb_build_object('email_source','outlook','retry_attempt',n,'job_type','registration'),\n                    '2026-11-24T00:00:00+00:00','2026-11-24T00:00:00+00:00'\n                FROM generate_series(1,501) n RETURNING id",
            (root["email"], root_id, root_id),
        )
        jobs = [row["id"] for row in cur.fetchall()]
    return jobs


def facts_501_unprojected_same_root_jobs_use_bounded_payloads_and_monotonic_runs_9(jobs, task):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT count(*) AS n,max(run_no) AS highest FROM {store._table('operation_runs')} WHERE task_id=%s",
            (task["id"],),
        )
        count = cur.fetchone()
        cur.execute(f"SELECT source_id FROM {store._table('operation_runs')} WHERE id=%s", (task["last_run_id"],))

        observed_9_1 = cur.fetchone()["source_id"]
    return (count, observed_9_1)


def facts_unprojected_job_prelocks_its_existing_batch_and_missing_queue_anchor_10():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"DELETE FROM {common._table('operation_projection_queue')}")
        cur.execute(
            f"SELECT id FROM {common._table('operation_batches')}\n                WHERE source_system='registration_batches' AND source_id=%s",
            ("existing-batch-before-unprojected",),
        )
        batch_id = cur.fetchone()["id"]
    return batch_id
