"""历史注册作业写入统一 Task 与 Run 的兼容投影。"""
from __future__ import annotations

from core.operations import run_log as task_run_log
from core.operations.stages import normalize_stage
from core.storage import postgres as postgres_store
from core.storage.operations import common as _common
from core.storage.operations import projection_orm as orm
from core.storage.orm.operation_entities import RegistrationAttempt as Attempt, OperationTask as Task, OperationRun as Run
from core.storage.orm.record_entities import MODELS
from core.storage.registration import orm_facts
from sqlalchemy import case, func, or_
from sqlalchemy.dialects.postgresql import insert
from core.storage.orm.operation_commands import columns
from core.storage.operations.projection_batches import _upsert_batch
from core.storage.operations.projection_registration_attempt import (
    _lookup_task,
    _next_registration_actions,
    _registration_run_cause_summary,
    _registration_task_type,
    _upsert_attempt,
)
from core.storage.operations.projection_registration_run import (
    _refresh_registration_task_latest_run,
    _upsert_registration_progress_events,
)


def _upsert_registration_job(cur, job: dict, accounts_by_id: dict[int, dict], accounts_by_email: dict[str, dict]) -> int:
    job_id = int(job["id"])
    root_job_id = int(job.get("root_job_id") or job_id)
    task_type = _registration_task_type(job)
    task_source_id = f"{root_job_id}:{task_type}"
    task_table = _common._table("operation_tasks")
    account = None
    if job.get("account_id") is not None:
        account = accounts_by_id.get(int(job["account_id"]))
    if account is None and job.get("email"):
        account = accounts_by_email.get(str(job.get("email") or "").strip().lower())
    attempt_id = _upsert_attempt(cur, root_job_id=root_job_id, job=job, account=account)
    # Attempt 是已确认远端事实的来源。兼容旧 job 的 account=None 推断
    # 不能覆盖 confirmed/request_unknown/deactivated 等持久化状态。
    persisted_attempt = orm.first(cur, Attempt, Attempt.id == attempt_id,
        fields=[Attempt.checkpoint, Attempt.remote_identity_state, Attempt.remote_account_state,
                Attempt.local_account_state, Attempt.target_status])
    state = dict(persisted_attempt) if persisted_attempt else _common._account_state(account)
    projection_data = {
        "legacy_root_job_id": root_job_id,
        "latest_legacy_job_id": job_id,
        # 线路号属于本次 Run 的上下文；投影器据此隔离晚到的旧线路事件。
        "route_attempt_no": max(1, int(job.get("route_attempt_no") or 1)),
        "selected_route_attempt_no": max(1, int(job.get("route_attempt_no") or 1)),
    }
    if isinstance(job.get("config_snapshot"), dict):
        projection_data["config_snapshot"] = dict(job["config_snapshot"])
    # A separate projection schema owns a different Attempt sequence. The
    # registration Job must retain the link written by the registration store.
    if _common._schema_name() == postgres_store.schema_name():
        Job = MODELS['registration_jobs']
        orm_facts.change(cur, Job, {'attempt_id': attempt_id}, Job.id == job_id, Job.attempt_id.is_(None))
    batch_id = None
    legacy_batch_id = str(job.get("batch_id") or "").strip()
    if legacy_batch_id:
        batch_id = _upsert_batch(
            cur,
            source_system="registration_batches",
            source_id=legacy_batch_id,
            batch_type="registration" if task_type == "registration" else "retry",
            title="注册批次" if task_type == "registration" else "注册补跑批次",
            requested_count=int(job.get("batch_size") or 1),
            created_by="webui",
            created_at=_common._legacy_registration_timestamp(job.get("created_at")),
            data={"legacy_batch_id": legacy_batch_id, "workers": job.get("batch_workers")},
        )
    parent_task_id = None
    if task_type != "registration":
        parent_task_id = _lookup_task(cur, "registration_chains", f"{root_job_id}:registration")
    status = _common._status(job.get("status"))
    safe_run_summary = _registration_run_cause_summary(cur, job_id, job_status=status)
    error_category, error_code, error_message = _common._error_fields(
        job.get("error_message"), stage=str(job.get("progress_stage") or ""), task_type=task_type,
        result_summary=safe_run_summary, task_status=status,
    )
    created_at = _common._legacy_registration_timestamp(job.get("created_at")) or _common._now()
    completed_at = (
        _common._legacy_registration_timestamp(job.get("completed_at"))
        if status in _common._TERMINAL_STATUSES else None
    )
    updated_at = _common._legacy_registration_timestamp(job.get("updated_at")) or completed_at or _common._now()
    started_at = _common._legacy_registration_timestamp(job.get("started_at"))
    source_system = "registration_chains"
    task_uuid = _common._uuid("task", f"{source_system}:{task_source_id}")
    next_actions = _next_registration_actions(
        job, account, state["target_status"],
        remote_identity_state=state["remote_identity_state"],
        remote_account_state=state["remote_account_state"],
    )
    statement = insert(Task).values(
        task_uuid=task_uuid, source_system=source_system, source_id=task_source_id,
        batch_id=batch_id, parent_task_id=parent_task_id, task_type=task_type,
        target_type='account' if task_type in {'codex_retry', 'twofa_retry'} and account else 'registration_attempt',
        target_id=int(account['id']) if account and task_type in {'codex_retry', 'twofa_retry'} else attempt_id,
        attempt_id=attempt_id, account_id=int(account['id']) if account else None,
        email_snapshot=str((account or {}).get('email') or job.get('email') or '')[:320], requested_action=task_type,
        status=status, target_status=state['target_status'], current_stage=normalize_stage(job.get('progress_stage')),
        next_actions=_common._decode(_common._json(next_actions)), error_category=error_category,
        error_code=error_code, error_message=error_message, trigger='manual_retry' if job.get('parent_job_id') else 'manual',
        created_at=created_at, updated_at=updated_at, completed_at=completed_at,
        data=_common._decode(_common._json(projection_data)),
    )
    excluded = statement.excluded
    changes = {
        **{key: func.coalesce(getattr(excluded, key), getattr(Task, key))
           for key in ('batch_id', 'parent_task_id', 'account_id')},
        **{key: getattr(excluded, key) for key in ('attempt_id', 'status', 'target_status', 'current_stage',
            'next_actions', 'error_category', 'error_code', 'error_message', 'completed_at')},
        'email_snapshot': case((excluded.email_snapshot != '', excluded.email_snapshot), else_=Task.email_snapshot),
        'data': Task.data.op('||')(excluded.data),
    }
    changes['updated_at'] = case(
        (or_(*(getattr(Task, key).is_distinct_from(value) for key, value in changes.items())), func.now()),
        else_=Task.updated_at)
    statement = statement.on_conflict_do_update(index_elements=[Task.source_system, Task.source_id],
                                               set_=changes).returning(Task.id)
    task_id = int(orm.execute_rows(cur, statement)[0]['id'])
    if task_type == "registration":
        orm.change(cur, Task, {'root_task_id': Task.id}, Task.id == task_id, Task.root_task_id.is_(None))
        orm.change(cur, Attempt, {'root_task_id': task_id}, Attempt.id == attempt_id)
    else:
        root_task_id = parent_task_id or task_id
        orm.change(cur, Task, {'root_task_id': root_task_id}, Task.id == task_id)
    retry_attempt = int(job.get("retry_attempt") or 0)
    run_no = max(1, retry_attempt + 1)
    run_uuid = _common._uuid("run", f"registration_jobs:{job_id}")
    progress_steps = job.get("progress_steps") if isinstance(job.get("progress_steps"), dict) else {}
    existing_run = orm.first(cur, Run, Run.source_system == 'registration_jobs', Run.source_id == str(job_id))
    if not existing_run:
        next_run = orm.first(cur, Run, Run.task_id == task_id, fields=[(func.coalesce(func.max(Run.run_no), 0) + 1).label("n")])
        run_no = max(run_no, int(next_run["n"]))
    run_log_file = str(job.get("log_file") or "").strip() or task_run_log.build_path(
        task_uuid=task_uuid, run_no=run_no, run_uuid=run_uuid,
    )
    statement = insert(Run).values(
        run_uuid=run_uuid, task_id=task_id, run_no=run_no, source_system='registration_jobs', source_id=str(job_id),
        status=status, execution_id=str(job.get('job_uuid') or '') or None,
        progress_stage=normalize_stage(job.get('progress_stage')),
        progress_steps=_common._decode(_common._json(progress_steps)), started_at=started_at, completed_at=completed_at,
        duration_ms=_common._duration(started_at, completed_at), error_category=error_category,
        error_code=error_code, error_message=error_message,
        result_summary=_common._decode(_common._json({'account_id': (account or {}).get('id'),
            'retry_action': job.get('retry_action'), **safe_run_summary})), log_file=run_log_file, created_at=created_at,
        data=_common._decode(_common._json({
            'legacy_job_id': job_id, 'parent_job_id': job.get('parent_job_id'),
            'route_attempt_no': max(1, int(job.get('route_attempt_no') or 1)),
            'selected_route_attempt_no': max(1, int(job.get('route_attempt_no') or 1)),
            'route_attempts': job.get('route_attempts') or [], 'failure_stage': job.get('failure_stage'),
            **({'config_snapshot': dict(job['config_snapshot'])} if isinstance(job.get('config_snapshot'), dict) else {}),
        })),
    )
    excluded = statement.excluded
    statement = statement.on_conflict_do_update(index_elements=[Run.source_system, Run.source_id], set_={
        **{key: getattr(excluded, key) for key in ('task_id', 'status', 'progress_stage', 'progress_steps',
            'started_at', 'completed_at', 'duration_ms', 'error_category', 'error_code', 'error_message',
            'result_summary', 'log_file')},
        'run_no': Run.run_no if existing_run else excluded.run_no, 'data': Run.data.op('||')(excluded.data),
    }).returning(*columns(Run))
    projected_run = orm.execute_rows(cur, statement)[0]
    run_id = int(projected_run["id"])
    _upsert_registration_progress_events(
        cur, job_id=job_id, task_id=task_id, run_id=run_id, task_type=task_type,
        progress_steps=progress_steps, updated_at=updated_at,
    )
    if (existing_run and existing_run.get("diagnostic") is not None
            and projected_run["status"] in _common._TERMINAL_STATUSES | {"request_unknown", "manual_reconcile"}
            and any(existing_run.get(key) != projected_run.get(key) for key in (
                "status", "completed_at", "error_category", "error_code", "error_message",
                "result_summary", "progress_stage", "progress_steps", "data",
            ))):
        from core.storage.operations.diagnostics import maintain_terminal_diagnostic_cur

        maintain_terminal_diagnostic_cur(
            cur, run=projected_run, observation=None, legacy={}, only_if_source_changed=True,
            rule_id="registration_result_sync", reason="注册正式结果同步后维护已保存诊断",
        )
    _refresh_registration_task_latest_run(
        cur, job=job, job_id=job_id, account=account, state=state, task_id=task_id, task_table=task_table,
        task_type=task_type, status=status,
    )
    return task_id
