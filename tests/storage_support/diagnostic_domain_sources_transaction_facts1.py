"""固定 SQL 场景，只回传已加载的观测值。"""

import json
from core.storage.operations import common
from core.storage.operations.diagnostic_domain_sources import summary_source_sql
from core.storage.operations.diagnostic_reads import selected_diagnostic_source_cur
from core.storage.operations import common, diagnostic_revisions
from psycopg.types.json import Jsonb
from tests.storage_support.isolation import require_isolated


def project_facts_1(value):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT {summary_source_sql('s')} AS result FROM (VALUES (%s::jsonb)) src(s)", (json.dumps(value),)
        )
        return cur.fetchone()["result"]


def seed_run_facts_2():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO {common._table('operation_tasks')}\n        (task_uuid,source_system,source_id,task_type,target_type,requested_action,status,completed_at)\n        VALUES ('source-task','native_operations','source-task','twofa_setup','account','twofa_setup','failed',now())\n        RETURNING id"
        )
        task_id = cur.fetchone()["id"]
        cur.execute(
            f"INSERT INTO {common._table('operation_runs')}\n        (run_uuid,task_id,run_no,source_system,source_id,status,execution_id,completed_at,error_code)\n        VALUES ('source-run',%s,1,'native_operations','source-run','failed','source-execution',now(),'internal.storage')\n        RETURNING id",
            (task_id,),
        )
        return cur.fetchone()["id"]


def token_facts_3(run_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        join, basis = selected_diagnostic_source_cur(cur, run_alias="r", source_systems=None)
        cur.execute(f"SELECT {basis} AS token FROM {common._table('operation_runs')} r {join} WHERE r.id=%s", (run_id,))
        return cur.fetchone()["token"]


def materialize_facts_4(observation, run_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        proposal = diagnostic_revisions.prepare_diagnostic_proposal_cur(
            cur, run_id=run_id, observation=observation, rule_id="source-freshness", reason="核验真实数据库来源指纹"
        )
        result = diagnostic_revisions.apply_diagnostic_correction_cur(
            cur, proposal=proposal, change_key=f"source-{run_id}"
        )
    return proposal, result


def event_scope_changes_keep_snapshot_and_invalidate_maintenance_evidence_facts_5(run_id, task_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO {common._table('operation_events')}\n        (event_uuid,task_id,run_id,source_system,source_id,event_type,stage,message,error_code,detail)\n        VALUES ('source-event',%s,%s,'test','source-event','stage.failed','twofa','','internal.storage','{{}}')\n        RETURNING id",
            (task_id, run_id),
        )
        event_id = cur.fetchone()["id"]
    return event_id


def adopted_summary_changes_token_without_changing_saved_snapshot_facts_6(baseline, run_id, value):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common._table('operation_runs')} SET result_summary=%s WHERE id=%s",
            (Jsonb({**baseline, **value}), run_id),
        )


def job_identity_changes_token_without_changing_saved_snapshot_facts_7(job_id, summary):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common._table('operation_runs')} SET result_summary=%s,\n        diagnostic=NULL,diagnostic_revision=0 WHERE source_system='registration_jobs' AND source_id=%s\n        RETURNING id",
            (Jsonb(summary), str(job_id)),
        )
        run_id = cur.fetchone()["id"]
    return run_id


def registration_archive_changes_token_without_changing_saved_snapshot_facts_8(job_id):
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
