"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""

from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


def seed_database_1(count):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""INSERT INTO {common._table("operation_tasks")}
            (task_uuid,source_system,source_id,task_type,target_type,requested_action,status,completed_at)
            SELECT 'history-task-'||i,'native_operations','history-task-'||i,'twofa_setup','account','twofa_setup','failed',now()
            FROM generate_series(1,%s) i RETURNING id""",
            (count,),
        )
        task_ids = [row["id"] for row in cur.fetchall()]
        cur.execute(
            f"""INSERT INTO {common._table("operation_runs")}
            (run_uuid,task_id,run_no,source_system,source_id,status,execution_id,completed_at,error_code,error_message)
            SELECT 'history-run-'||id,id,1,'native_operations','history-run-'||id,'failed','execution-'||id,now(),
                'internal.storage','合成存储失败' FROM {common._table("operation_tasks")} WHERE id=ANY(%s) RETURNING id""",
            (task_ids,),
        )
        return [str(row["id"]) for row in cur.fetchall()]


def source_change_between_preview_and_apply_is_skipped_not_overwritten_database_4(ids):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {common._table('operation_runs')} SET error_message='新证据' WHERE id=%s", (int(ids[0]),))


def old_failure_event_without_domain_summary_is_materialized_from_owned_evidence_database_4(run, run_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common._table('operation_runs')} SET error_code=NULL,error_message='' WHERE id=%s", (int(run_id),)
        )
        cur.execute(
            f"""INSERT INTO {common._table("operation_events")}
            (event_uuid,task_id,run_id,source_system,source_id,event_type,stage,message,error_code)
            VALUES ('failure-only',%s,%s,'test','failure-only','stage.failed','twofa','写回失败','internal.storage') RETURNING id""",
            (run["task_id"], int(run_id)),
        )
        event_id = str(cur.fetchone()["id"])
    return event_id


def plan_preview_uses_final_country_receipt_and_discards_recovered_401_database_5(run, run_id):
    from psycopg.types.json import Jsonb

    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common._table('operation_tasks')} SET task_type='plan_check' WHERE id=%s", (run["task_id"],)
        )
        cur.execute(
            f"UPDATE {common._table('operation_runs')} SET status='partial_success',error_code=NULL,error_message='',result_summary='{{\"ok\":true}}' WHERE id=%s",
            (run_id,),
        )
        for ordinal, detail in enumerate(
            (
                {"ok": False, "country": "US", "error": "curl: (6) Could not resolve host"},
                {"ok": False, "country": "JP", "http_status": 401},
                {"ok": True, "country": "JP", "http_status": 200},
            )
        ):
            cur.execute(
                f"""INSERT INTO {common._table("operation_events")}
                (event_uuid,task_id,run_id,source_system,source_id,event_type,stage,message,detail)
                VALUES (%s,%s,%s,'test',%s,'promotion.query.recorded','plan_check','正式回执',%s)""",
                (f"country-{ordinal}", run["task_id"], run_id, str(ordinal), Jsonb(detail)),
            )


def legacy_registration_source_change_keeps_snapshot_until_explicit_maintenance_database_21(original):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common._table('registration_runs')} SET result_summary=jsonb_set(result_summary,'{{registration_diagnostics,http_status}}','429') WHERE id=%s",
            (original["id"],),
        )
