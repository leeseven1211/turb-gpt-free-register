"""原生批量重跑的固定历史状态；不接收表名、SQL 或任意更新片段。"""
from core.storage import records
from core.storage.operations import store
from tests.storage_support.native_retry_transactions import _connection


def fail_original_attempts(count):
    conn = _connection()
    with conn.cursor() as cur:
        cur.execute(f"""UPDATE {store._table('operation_runs')}
            SET status='failed',completed_at=now(),
                data=data || '{{"remote_intent":{{"kind":"remote_write"}},
                  "remote_receipt":{{"outcome":"unknown"}},"previous_only":"preserved"}}'::jsonb""")
        cur.execute(f"""UPDATE {store._table('operation_tasks')}
            SET status='failed',target_status='failed',completed_at=now(),
                error_code='prior_failure',data=data || '{{"task_only":"preserved"}}'::jsonb""")
        records.patch_rows_where_returning(records.ACCOUNTS,
            changes={"plan_check_status": "failed", "live_check_status": "failed",
                     "plan_check_http_status": 503, "live_check_http_status": 503},
            where="id=ANY(%s)", params=(list(range(1, count + 1)),), conn=conn, id_only=True)


def reset_historical_eligibility():
    conn = _connection()
    with conn.cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_runs')} SET status='failed'")
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='failed'")
        records.patch_rows_where_returning(records.ACCOUNTS,
            changes={"plan_check_status": "failed", "live_check_status": "failed"},
            where="TRUE", params=(), conn=conn, id_only=True)


def reject_task(task_id):
    with _connection().cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET target_status='account_deactivated' WHERE id=%s", (task_id,))


def original_preconditions(originals):
    with _connection().cursor() as cur:
        for index, changes in ((0, "status='deactivated'"), (1, "target_status='deactivated'"),
                (4, "source_system='registration_jobs'"), (5, "source_system='account_action_tasks'"),
                (6, "status='request_unknown'"), (7, "status='queued'")):
            cur.execute(f"UPDATE {store._table('operation_tasks')} SET {changes} WHERE id=%s", (originals[index]["task_id"],))
        cur.execute(f"""UPDATE {store._table('operation_runs')}
                    SET result_summary='{{"status":"deactivated"}}'::jsonb WHERE id=%s""", (originals[2]["run_id"],))
        cur.execute(f"""UPDATE {store._table('operation_runs')}
                    SET result_summary='{{"requested_status":"deactivated"}}'::jsonb WHERE id=%s""", (originals[3]["run_id"],))
        cur.execute(f"UPDATE {store._table('operation_runs')} SET status='request_unknown' WHERE id=%s", (originals[6]["run_id"],))
        cur.execute(f"UPDATE {store._table('operation_runs')} SET status='running' WHERE id=%s", (originals[8]["run_id"],))


def legacy_batch(batch_id, original):
    with _connection().cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_batches')} SET status='failed',failed_count=1 WHERE id=%s", (batch_id,))
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET batch_id=%s WHERE id=%s", (batch_id, original["task_id"]))
        cur.execute(f"UPDATE {store._table('operation_runs')} SET batch_id=%s WHERE id=%s", (batch_id, original["run_id"]))


def old_codex_timestamp(timestamp, *, valid=False):
    changes = {"updated_at": timestamp}
    if valid:
        changes.update(codex_status="success", codex_credential_state="valid")
    records.patch_row(records.ACCOUNTS, 1, changes, conn=_connection())


def failed_attempt(original):
    with _connection().cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_runs')} SET status='failed' WHERE id=%s", (original["run_id"],))
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='failed' WHERE id=%s", (original["task_id"],))


def partial_parent(parent, *, original=None, job_id=None):
    with _connection().cursor() as cur:
        if job_id is None:
            cur.execute(f"UPDATE {store._table('operation_runs')} SET status='partial_success' WHERE id=%s", (parent["run"]["id"],))
        else:
            cur.execute(f"UPDATE {store._table('operation_runs')} SET status='partial_success',source_id=%s WHERE id=%s",
                        (str(job_id), parent["run"]["id"]))
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='partial_success' WHERE id=%s", (parent["id"],))
        if original is not None:
            cur.execute(f"UPDATE {store._table('operation_tasks')} SET parent_task_id=%s WHERE id=%s", (parent["id"], original["task_id"]))


def ninth_attempt(task_id, run_id):
    with _connection().cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_runs')} SET status='failed',run_no=9,resource_family='prior_special_family' WHERE id=%s", (run_id,))
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='failed' WHERE id=%s", (task_id,))


def close_managed_round(batch_id):
    conn = _connection()
    with conn.cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_runs')} SET status='failed',completed_at=now()")
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='failed',completed_at=now()")
        cur.execute(f"UPDATE {store._table('operation_batch_target_rounds')} SET chain_state='closed',chain_closed_at=now() WHERE batch_id=%s", (batch_id,))
        records.patch_rows_where_returning(records.ACCOUNTS, changes={"plan_check_status": "failed"},
            where="TRUE", params=(), conn=conn, id_only=True)
