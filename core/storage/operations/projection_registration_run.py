"""历史注册 Run 的进度事件及所属 Task 的当前运行投影。"""
from __future__ import annotations

from core.operations.stages import normalize_stage
from core.storage import postgres as postgres_store
from core.storage import records as record_store
from core.storage.operations import common as _common
from core.storage.operations.projection_registration_attempt import _next_registration_actions


def _upsert_registration_progress_events(
    cur, *, job_id: int, task_id: int, run_id: int, task_type: str, progress_steps: dict, updated_at,
) -> None:
    for raw_stage, current_step in progress_steps.items():
        current_step = current_step if isinstance(current_step, dict) else {}
        transitions = [dict(item) for item in current_step.get("transitions") or [] if isinstance(item, dict)]
        if not transitions or current_step.get("transition_id") not in {item.get("transition_id") for item in transitions}:
            transitions.append(current_step)
        for raw_step in transitions:
            step = raw_step if isinstance(raw_step, dict) else {}
            stage = normalize_stage(raw_stage)
            state_value = str(step.get("state") or "pending")
            level = "ERROR" if state_value in {"failed", "stopped"} else "INFO"
            category, code, _ = _common._error_fields(
                step.get("detail") if level == "ERROR" else None, stage=stage, task_type=task_type,
            )
            transition_id = str(step.get("transition_id") or "")
            event_source_system = "registration_progress_events" if transition_id else "registration_progress"
            event_source_id = f"{job_id}:stage:{raw_stage}" + (f":{transition_id}" if transition_id else "")
            occurred_at = _common._registration_progress_occurrence(step, state_value)
            cur.execute(
                f"""
                INSERT INTO {_common._table('operation_events')} (
                    event_uuid, task_id, run_id, source_system, source_id, created_at, level,
                    stage, event_type, error_category, error_code, message, detail
                ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb)
                ON CONFLICT (source_system, source_id) DO UPDATE SET
                    task_id=EXCLUDED.task_id, run_id=EXCLUDED.run_id,
                    created_at=CASE WHEN EXCLUDED.detail->>'event_time_known'='true'
                                    THEN EXCLUDED.created_at ELSE {_common._table('operation_events')}.created_at END,
                    level=EXCLUDED.level, stage=EXCLUDED.stage, event_type=EXCLUDED.event_type,
                    error_category=EXCLUDED.error_category, error_code=EXCLUDED.error_code,
                    message=EXCLUDED.message, detail=EXCLUDED.detail
                """,
                (
                    transition_id or _common._uuid("event", f"registration_progress:{event_source_id}"), task_id, run_id,
                    event_source_system,
                    event_source_id,
                    occurred_at or _common._legacy_registration_timestamp(step.get("started_at"))
                    or updated_at or _common._now(),
                    level, stage, f"stage.{state_value}", category, code,
                    _common._text(step.get("detail") or state_value, 1200),
                    _common._json({
                        "state": state_value, "step_state": state_value, "raw_stage": raw_stage,
                        "started_at": step.get("started_at"), "completed_at": step.get("completed_at"),
                        "occurred_at": step.get("occurred_at"),
                        "event_time_known": occurred_at is not None,
                        "evidence": step.get("evidence") or "legacy_derived",
                        "route_attempt_no": step.get("route_attempt_no"),
                        "step_instance_id": step.get("step_instance_id") or step.get("transition_id"),
                    }),
                ),
            )


def _refresh_registration_task_latest_run(
    cur, *, job: dict, job_id: int, account: dict | None, state: dict, task_id: int, task_table: str,
    task_type: str, status: str,
) -> None:
    # A retry shares the logical task with its parent.  An older sync callback
    # may arrive after the newer attempt has started, so selecting by run_no
    # alone can temporarily put the task back into a historical terminal state.
    # Prefer any active run first, then fall back to the newest terminal run.
    cur.execute(
        f"""
        SELECT id, run_no, source_id, status, progress_stage, data,
               error_category, error_code, error_message, completed_at
        FROM {_common._table('operation_runs')}
        WHERE task_id=%s
        ORDER BY CASE WHEN status IN ('queued','running','cancelling','settling') THEN 0 ELSE 1 END,
                 run_no DESC, id DESC
        LIMIT 1
        """,
        (task_id,),
    )
    latest = cur.fetchone()
    latest_job = job
    latest_source_id = str(latest.get("source_id") or "") if latest else ""
    if latest and latest_source_id.isdigit() and latest_source_id != str(job_id):
        cur.execute(
            f"SELECT * FROM {postgres_store.qualified(record_store.JOBS.name)} WHERE id=%s",
            (int(latest_source_id),),
        )
        raw_latest_job = cur.fetchone()
        if raw_latest_job:
            latest_job = record_store.merge_row(record_store.JOBS, dict(raw_latest_job)) or dict(raw_latest_job)
    latest_status = str(latest["status"] or "queued") if latest else status
    latest_next_actions = (
        [] if latest_status in _common._ACTIVE_RUN_STATUSES
        else _next_registration_actions(
            latest_job, account, state["target_status"],
            remote_identity_state=state["remote_identity_state"],
            remote_account_state=state["remote_account_state"],
        )
    )
    cur.execute(
        f"""
        UPDATE {task_table} SET
            updated_at=CASE WHEN
                {task_table}.last_run_id IS DISTINCT FROM %s
                OR {task_table}.status IS DISTINCT FROM %s
                OR {task_table}.current_stage IS DISTINCT FROM %s
                OR {task_table}.error_category IS DISTINCT FROM %s
                OR {task_table}.error_code IS DISTINCT FROM %s
                OR {task_table}.error_message IS DISTINCT FROM %s
                OR {task_table}.completed_at IS DISTINCT FROM %s
                OR {task_table}.next_actions IS DISTINCT FROM %s::jsonb
                THEN now() ELSE {task_table}.updated_at END,
            last_run_id=%s, status=%s, current_stage=%s,
            error_category=%s, error_code=%s, error_message=%s,
            completed_at=%s, next_actions=%s::jsonb
        WHERE id=%s
        """,
        (
            latest["id"], latest_status, latest["progress_stage"], latest["error_category"],
            latest["error_code"], latest["error_message"], latest["completed_at"],
            _common._json(latest_next_actions),
            latest["id"], latest_status, latest["progress_stage"], latest["error_category"],
            latest["error_code"], latest["error_message"], latest["completed_at"],
            _common._json(latest_next_actions), task_id,
        ),
    )
    if task_type == "registration_resume" and (_common._decode(latest.get("data")) or {}).get("completion_handoff"):
        from core.storage.operations import registration_completion

        registration_completion.reconcile(cur, int(latest["id"]), enqueue_projection=False)


def _project_cancelled_registration_jobs(ids: list[int], *, completed_at: str, error_message: str) -> None:
    """更新已有兼容投影，保持 Job/RegistrationRun 为实际取消来源。"""
    from core.storage.operations import projection, schema

    schema.init_operation_schema()
    source_ids = [str(job_id) for job_id in ids]
    task_table = _common._table("operation_tasks")
    run_table = _common._table("operation_runs")

    def write():
        with _common._connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"""
                WITH locked_tasks AS MATERIALIZED (
                    SELECT task.id
                    FROM {task_table} task
                    WHERE EXISTS (
                        SELECT 1 FROM {run_table} run
                        WHERE run.task_id=task.id AND run.source_system='registration_jobs'
                          AND run.source_id = ANY(%s) AND run.status='queued'
                    )
                    ORDER BY task.id FOR UPDATE OF task
                ), cancelled AS (
                    UPDATE {run_table} run
                    SET status='cancelled', progress_stage='complete',
                        completed_at=%s, error_message=%s
                    FROM locked_tasks task
                    WHERE run.task_id=task.id AND run.source_system='registration_jobs' AND run.source_id = ANY(%s)
                      AND run.status='queued'
                    RETURNING run.id, run.task_id
                )
                UPDATE {task_table} task
                SET status='cancelled', current_stage='complete', completed_at=%s,
                    error_message=%s, updated_at=now()
                FROM cancelled
                WHERE task.id=cancelled.task_id AND task.last_run_id=cancelled.id
                  AND task.status='queued'
                RETURNING task.batch_id
                """,
                (source_ids, completed_at, error_message, source_ids, completed_at, error_message),
            )
            return sorted({int(row["batch_id"]) for row in cur.fetchall() if row["batch_id"] is not None})

    try:
        batch_ids = projection._run_projection_write_with_retry(write, operation_name="cancel_pending_jobs_many")
        for batch_id in batch_ids:
            projection.enqueue_batch_projection(
                batch_id, reason="registration_jobs_cancelled", source_system="registration_jobs",
            )
    except Exception:
        projection.logger.exception("同步批量取消注册任务投影失败")
