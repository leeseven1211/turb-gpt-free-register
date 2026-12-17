"""历史注册 Run 的进度事件及所属 Task 的当前运行投影。"""
from __future__ import annotations

from core.operations.stages import normalize_stage
from core.storage import postgres as postgres_store
from core.storage import records as record_store
from core.storage.operations import common as _common
from core.storage.operations import projection_orm as orm
from core.storage.operations.projection_event_writer import write_events
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task
from sqlalchemy import case, func, or_
from core.storage.orm.record_entities import MODELS
from core.storage.registration import orm_facts
from core.storage.operations.projection_registration_attempt import _next_registration_actions


def _upsert_registration_progress_events(cur, **kwargs) -> None:
    write_events(cur, registration_progress_events(**kwargs))


def registration_progress_events(
    *, job_id: int, task_id: int, run_id: int, task_type: str,
    progress_steps: dict | list[tuple[str, dict]], updated_at,
) -> list[dict]:
    pending = []
    steps = progress_steps.items() if isinstance(progress_steps, dict) else progress_steps
    for raw_stage, current_step in steps:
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
            pending.append({
                'event_uuid': transition_id or _common._uuid('event', f'registration_progress:{event_source_id}'),
                'task_id': task_id, 'run_id': run_id, 'source_system': event_source_system, 'source_id': event_source_id,
                'created_at': occurred_at or _common._legacy_registration_timestamp(step.get('started_at')) or updated_at or _common._now(),
                'level': level, 'stage': stage, 'event_type': f'stage.{state_value}', 'error_category': category,
                'error_code': code, 'message': _common._text(step.get('detail') or state_value, 1200),
                'detail': _common._decode(_common._json({
                    'state': state_value, 'step_state': state_value, 'raw_stage': raw_stage,
                    'started_at': step.get('started_at'), 'completed_at': step.get('completed_at'),
                    'occurred_at': step.get('occurred_at'), 'event_time_known': occurred_at is not None,
                    'evidence': step.get('evidence') or 'legacy_derived', 'route_attempt_no': step.get('route_attempt_no'),
                    'step_instance_id': step.get('step_instance_id') or step.get('transition_id'),
                })),
            })
    return pending


def _refresh_registration_task_latest_run(
    cur, *, job: dict, job_id: int, account: dict | None, state: dict, task_id: int, expected_run_id: int | None,
    task_type: str, status: str, projected_id: int,
) -> bool:
    # 历史注册来源的迟到活动状态不能重新占据当前 Task。其他类型的
    # 原生 Run 沿用原来的活动优先规则。
    latest = orm.first(cur, Run, Run.task_id == task_id,
        or_(Run.source_system.is_distinct_from("registration_jobs"), Run.source_id == str(job_id)),
        fields=[Run.id, Run.run_no, Run.source_id, Run.status, Run.progress_stage, Run.data,
                Run.error_category, Run.error_code, Run.error_message, Run.completed_at],
        order=(case((Run.status.in_(['queued', 'running', 'cancelling', 'settling']), 0), else_=1),
               Run.run_no.desc(), Run.id.desc()), limit=1)
    latest_job = job
    latest_source_id = str(latest.get("source_id") or "") if latest else ""
    if latest and latest_source_id.isdigit() and latest_source_id != str(job_id):
        Job = MODELS['registration_jobs']
        raw_latest_job = orm_facts.first(cur, Job, Job.id == int(latest_source_id))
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
    values = {
        'last_run_id': latest['id'], 'status': latest_status, 'current_stage': latest['progress_stage'],
        'error_category': latest['error_category'], 'error_code': latest['error_code'],
        'error_message': latest['error_message'], 'completed_at': latest['completed_at'],
        'next_actions': _common._decode(_common._json(latest_next_actions)),
    }
    # 当前 Job 的状态和错误已随 Task 落库。切换指针或选中原生 Run 才需要第二次写。
    if latest["id"] != projected_id or expected_run_id != projected_id:
        changed = or_(*(getattr(Task, key).is_distinct_from(value) for key, value in values.items()))
        expected = Task.last_run_id.is_not_distinct_from(expected_run_id)
        if not orm.change(cur, Task, {**values, "updated_at": func.now()}, Task.id == task_id, expected, changed):
            if not orm.first(cur, Task, Task.id == task_id, expected, fields=[Task.id]):
                return False
    if task_type == "registration_resume" and (_common._decode(latest.get("data")) or {}).get("completion_handoff"):
        from core.storage.operations import registration_completion

        registration_completion.reconcile(cur, int(latest["id"]), enqueue_projection=False)
    return True


def _project_cancelled_registration_jobs(ids: list[int], *, completed_at: str, error_message: str) -> bool:
    """仅在每条当前任务均已收口、涉及的批次均已入队后确认投影。"""
    from core.storage.operations import projection, schema

    schema.init_operation_schema()
    source_ids = sorted({str(job_id) for job_id in ids})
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
            rows = cur.fetchall()
            return len(rows), sorted({int(row["batch_id"]) for row in rows if row["batch_id"] is not None})

    try:
        applied, batch_ids = projection._run_projection_write_with_retry(write, operation_name="cancel_pending_jobs_many")
        # 每个来源至多对应一条 Run，且一个 Task 只有一个当前 Run。
        # 缺投影或旧 Run 只能部分收口，保留整批待办交给完整同步补齐。
        complete = applied == len(source_ids)
        for batch_id in batch_ids:
            queued = projection.enqueue_batch_projection(
                batch_id, reason="registration_jobs_cancelled", source_system="registration_jobs",
            )
            if not queued or queued.get("batch_id") != batch_id:
                complete = False
        return complete
    except Exception:
        projection.logger.exception("同步批量取消注册任务投影失败")
        return False
