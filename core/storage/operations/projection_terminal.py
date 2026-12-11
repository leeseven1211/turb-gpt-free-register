"""按历史终态证据修复待完成的 Run 与 Task 投影。"""
from __future__ import annotations

from core.storage.operations import common as _common


def _repair_terminal_run_projection(cur, batch_id: int) -> int:
    """在同一事务中修复 Run 终态与诊断，不锁定 Task 或批次行。"""
    repaired = 0
    cur.execute("SELECT to_regclass(%s) AS name", (f"{_common._schema_name()}.registration_runs",))
    if cur.fetchone()["name"]:
        fact_statuses = (
            "success", "partial_success", "failed", "stopped", "cancelled", "interrupted",
            "request_unknown", "manual_reconcile",
        )
        fact_placeholders = ", ".join("%s" for _ in fact_statuses)
        # 同一 Attempt 的旧终态只能收口同一 Job 的投影，不能套到新重跑。
        # 缺少 job_id 的历史事实无法确认归属，保留原投影等待明确来源。
        cur.execute(
            f"""
            WITH latest_fact AS (
                SELECT
                       task.id AS task_id, run.id AS operation_run_id,
                       rr.status AS fact_status, rr.completed_at AS fact_completed_at,
                       rr.error_message AS fact_error_message,rr.result_summary AS fact_summary
                FROM {_common._table('operation_tasks')} task
                JOIN {_common._table('operation_runs')} run ON run.task_id=task.id
                    AND run.source_system='registration_jobs'
                JOIN {_common._table('registration_runs')} rr ON rr.attempt_id=task.attempt_id
                    AND rr.job_id::text=run.source_id
                WHERE task.batch_id=%s
                  AND rr.status IN ({fact_placeholders})
            )
            UPDATE {_common._table('operation_runs')} run
            SET status=CASE latest_fact.fact_status
                           WHEN 'request_unknown' THEN 'attention_required'
                           WHEN 'manual_reconcile' THEN 'attention_required'
                           ELSE latest_fact.fact_status END,
                completed_at=COALESCE(run.completed_at, latest_fact.fact_completed_at, now()),
                error_message=COALESCE(run.error_message, latest_fact.fact_error_message), heartbeat_at=now()
            FROM latest_fact
            WHERE run.id=latest_fact.operation_run_id
              AND run.status IN ('queued','running','cancelling','settling')
            RETURNING run.id,run.status,run.diagnostic_revision,latest_fact.fact_summary
            """,
            (int(batch_id), *fact_statuses),
        )
        from core.operations.diagnostics.adapters.registration import registration_observation
        from core.storage.operations.diagnostic_bulk import write_terminal_run_diagnostics_cur

        rows = cur.fetchall()
        repaired = len(rows)
        updates = {}
        for row in rows:
            if row["diagnostic_revision"] != 0:
                continue
            facts = _common._decode(row["fact_summary"])
            marker = facts.get("registration_diagnostic_source") if isinstance(facts, dict) else None
            source = facts if isinstance(marker, dict) and marker.get("version") == 1 else None
            updates[row["id"]] = registration_observation(
                source, status=row["status"], driver=marker.get("driver") if source is not None else None,
            )
        write_terminal_run_diagnostics_cur(cur, observations=updates, source_systems=("registration_jobs",))
    return repaired


def _repair_terminal_task_projection(cur, batch_id: int) -> int:
    """按当前最新 Run 收口任务，不持有 Run 或批次写锁。"""
    terminal_statuses = tuple(sorted(_common._TERMINAL_STATUSES))
    placeholders = ", ".join("%s" for _ in terminal_statuses)
    cur.execute(
        f"""
        WITH latest AS (
            SELECT DISTINCT ON (run.task_id)
                   run.task_id, run.id AS run_id, run.status, run.completed_at, run.error_message
            FROM {_common._table('operation_runs')} run
            JOIN {_common._table('operation_tasks')} task ON task.id=run.task_id
            WHERE task.batch_id=%s
            ORDER BY run.task_id, run.run_no DESC, run.id DESC
        )
        UPDATE {_common._table('operation_tasks')} task
        SET status=latest.status, current_stage='complete',
            completed_at=COALESCE(task.completed_at, latest.completed_at),
            error_message=COALESCE(task.error_message, latest.error_message), updated_at=now()
        FROM latest
        WHERE task.id=latest.task_id
          AND (task.last_run_id IS NULL OR task.last_run_id=latest.run_id)
          AND latest.status IN ({placeholders})
          AND task.status IN ('queued','running','stopping','cancelling','settling','waiting')
        RETURNING task.id
        """,
        (int(batch_id), *terminal_statuses),
    )
    return len(cur.fetchall())
