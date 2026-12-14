"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""

import json
from core.storage import postgres as pg, registration
from tests.storage_support.isolation import require_isolated


def _fixture_database_5(attempt):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {pg.qualified('registration_attempts')} SET private_context=%s::jsonb WHERE id=%s",
            (json.dumps({"password": "原恢复密码", "submission_facts": [{"phase": "unknown"}]}), attempt["id"]),
        )


def _snapshot_database_1(attempt_id, job_id, run_id):
    require_isolated()
    with registration._connect() as conn, conn.cursor() as cur:
        result = {}
        for key, table, row_id in (
            ("run", "registration_runs", run_id),
            ("attempt", "registration_attempts", attempt_id),
            ("job", "registration_jobs", job_id),
        ):
            cur.execute(f"SELECT * FROM {pg.qualified(table)} WHERE id=%s", (row_id,))
            result[key] = dict(cur.fetchone())
        cur.execute(f"SELECT * FROM {pg.qualified('registration_events')} ORDER BY id")
        result["events"] = [dict(row) for row in cur.fetchall()]
        cur.execute(
            f"SELECT id, task_id, status, started_at, completed_at, duration_ms "
            f"FROM {pg.qualified('operation_runs')} WHERE source_system='registration_jobs' AND source_id=%s",
            (str(job_id),),
        )
        result["operation_execution"] = dict(cur.fetchone())
        cur.execute(
            f"SELECT * FROM {pg.qualified('operation_runs')} WHERE source_system='registration_jobs' AND source_id=%s",
            (str(job_id),),
        )
        result["operation_run"] = dict(cur.fetchone())
        cur.execute(
            f"SELECT * FROM {pg.qualified('operation_tasks')} WHERE id=%s", (result["operation_run"]["task_id"],)
        )
        result["operation_task"] = dict(cur.fetchone())
        for key, table in (("operation_events", "operation_events"), ("accounts", "registered_accounts")):
            cur.execute(f"SELECT * FROM {pg.qualified(table)} ORDER BY id")
            result[key] = [dict(row) for row in cur.fetchall()]
        return result


def correction_preserves_all_execution_and_recovery_facts_database_20(ids):
    require_isolated()
    with registration._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT error_code FROM {pg.qualified('operation_runs')} WHERE source_system='registration_jobs' AND source_id=%s",
            (str(ids[0]),),
        )
        observed_1 = cur.fetchone()["error_code"]
    return observed_1


def later_account_and_non_diagnostic_projection_facts_are_preserved_database_3(ids):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {pg.qualified('registration_attempts')} "
            "SET updated_at='2026-11-04T02:00:00+00:00', "
            "remote_identity_state='request_unknown', target_status='request_unknown' WHERE id=%s",
            (ids[1],),
        )
        cur.execute(
            f"UPDATE {pg.qualified('operation_runs')} "
            "SET result_summary=result_summary || %s::jsonb, data=data || %s::jsonb, "
            "progress_steps=%s::jsonb "
            "WHERE source_system='registration_jobs' AND source_id=%s",
            (
                json.dumps({"retained_fact": "不可覆盖", "otp_received": False}),
                json.dumps({"retained_data": "不可覆盖"}),
                json.dumps(
                    {
                        "email_otp": {
                            "state": "failed",
                            "detail": "旧失败文案",
                            "duration_ms": 120000,
                            "transitions": [{"state": "failed", "detail": "原事件"}],
                        }
                    }
                ),
                str(ids[0]),
            ),
        )


def successful_resume_attempt_times_and_projection_are_preserved_database_14(successful_run, successful_task):
    require_isolated()
    actuals = []
    with registration._connect() as conn, conn.cursor() as cur:
        for table, expected in (("operation_tasks", successful_task), ("operation_runs", successful_run)):
            cur.execute(f"SELECT * FROM {pg.qualified(table)} WHERE id=%s", (expected["id"],))
            actuals.append(dict(cur.fetchone()))
    return actuals


def historical_correction_does_not_replace_newer_current_task_error_database_2(ids):
    require_isolated()
    with registration._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO {pg.qualified('operation_runs')} "
            "(run_uuid, task_id, run_no, source_system, source_id, status, error_message) "
            f"SELECT run_uuid || '-newer', task_id, run_no+1, source_system, source_id || '-newer', "
            f"'running', '新执行错误' FROM {pg.qualified('operation_runs')} "
            "WHERE source_system='registration_jobs' AND source_id=%s RETURNING id, task_id",
            (str(ids[0]),),
        )
        newer = cur.fetchone()
        cur.execute(
            f"UPDATE {pg.qualified('operation_tasks')} "
            "SET last_run_id=%s, status='running', error_message='新执行错误' WHERE id=%s",
            (newer["id"], newer["task_id"]),
        )


def successful_linked_job_is_not_rewritten_database_2(ids):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('registration_jobs')} SET status='success' WHERE id=%s", (ids[0],))


def existing_received_code_evidence_prevents_timeout_correction_database_2(ids):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {pg.qualified('registration_runs')} SET result_summary=result_summary || %s::jsonb WHERE id=%s",
            (
                json.dumps(
                    {
                        "registration_diagnostics": {
                            "operation": "otp_validate",
                            "failure_kind": "transport_error",
                            "otp_received": True,
                        }
                    }
                ),
                ids[2],
            ),
        )


def plain_failed_run_keeps_its_error_prefix_and_sanitizes_extra_fields_database_2(ids):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {pg.qualified('registration_runs')} SET error_message='旧失败文案' WHERE id=%s", (ids[2],))
