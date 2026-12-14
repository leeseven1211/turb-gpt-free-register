"""任务筛选测试的固定事实建数与原始行快照。"""
import json
from core import operation_task_store
from tests.storage_support.isolation import require_isolated

def create_query_task(
    label, *, task_type="read-facet-alpha", status="waiting",
    target_status="success", stage="probe", runs=1, summary=None,
    task_error=None, hidden=False, created_second=0,
):
    """Insert inert facts directly; do not invoke workers or mutate status.

    When there are two Runs, the newest is success while the older remains
    active. The task's last_run_id deliberately points at that terminal Run.
    """
    require_isolated()
    stamp = f"2026-10-15T00:00:{created_second:02d}+00:00"
    with operation_task_store._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""INSERT INTO {operation_task_store._table('operation_tasks')}
                (task_uuid,source_system,source_id,task_type,target_type,
                 requested_action,status,target_status,current_stage,
                 email_snapshot,error_message,created_at,updated_at,data)
                VALUES (%s,'native_operations',%s,%s,'account','read_test',
                        %s,%s,%s,%s,%s,%s,%s,%s::jsonb) RETURNING id""",
            (f"read-candidate-{label}", label, task_type, status, target_status,
             stage, f"{label}@example.test", task_error, stamp, stamp,
             json.dumps({"deleted_by_user": hidden, "synthetic": True})),
        )
        task_id = int(cur.fetchone()["id"])
        run_ids = []
        for run_no in range(1, runs + 1):
            run_status = status if run_no == 1 else "success"
            run_summary = summary if run_no == 1 else {"marker": "newest-terminal-only"}
            cur.execute(
                f"""INSERT INTO {operation_task_store._table('operation_runs')}
                    (run_uuid,task_id,run_no,source_system,source_id,status,
                     progress_stage,result_summary,next_attempt_at,created_at)
                    VALUES (%s,%s,%s,'native_operations',%s,%s,%s,%s::jsonb,
                            '2099-01-01T00:00:00Z',%s) RETURNING id""",
                (f"read-candidate-{label}-{run_no}", task_id, run_no,
                 f"{label}:{run_no}", run_status, stage,
                 json.dumps(run_summary) if run_summary is not None else None, stamp),
            )
            run_ids.append(int(cur.fetchone()["id"]))
        if run_ids:
            cur.execute(
                f"UPDATE {operation_task_store._table('operation_tasks')} SET last_run_id=%s WHERE id=%s",
                (run_ids[-1], task_id),
            )
    return task_id, run_ids


def query_facts_snapshot():
    require_isolated()
    with operation_task_store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {operation_task_store._table('operation_tasks')} ORDER BY id")
        tasks = [dict(row) for row in cur.fetchall()]
        cur.execute(f"SELECT * FROM {operation_task_store._table('operation_runs')} ORDER BY id")
        runs = [dict(row) for row in cur.fetchall()]
    return tasks, runs


def set_active_winner_states(queued_run_id, failed_task_id):
    require_isolated()
    with operation_task_store._connect() as conn, conn.cursor() as cur:
        # 最新 queued Run 排除旧 running；最新终态 Run 也不得被旧运行中 Run 复活。
        cur.execute(f"UPDATE {operation_task_store._table('operation_runs')} SET status='queued' WHERE id=%s",
                    (queued_run_id,))
        cur.execute(f"UPDATE {operation_task_store._table('operation_tasks')} SET status='failed' WHERE id=%s",
                    (failed_task_id,))
