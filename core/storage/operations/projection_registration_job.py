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
from sqlalchemy import case, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from core.storage.orm.operation_commands import columns
from core.storage.operations.projection_batches import _upsert_batch
from core.storage.operations.projection_registration_attempt import (
    _lookup_task,
    _next_registration_actions,
    _registration_run_cause_summary,
    _registration_task_type,
    _upsert_attempt_state,
)
from core.storage.operations.projection_registration_run import (
    _refresh_registration_task_latest_run,
)


class ProjectionChanged(RuntimeError):
    """读取来源后，目标任务已切换当前 Run，需要重新定位。"""


def _current_task(cur, source_system, source_id, *, lock=False):
    statement = (
        select(Task.id, Task.attempt_id, Task.last_run_id, Task.root_task_id,
               Run.source_system, Run.source_id, Run.run_no, Run.status)
        .select_from(Task).outerjoin(Run, Run.id == Task.last_run_id)
        .where(Task.source_system == source_system, Task.source_id == source_id)
    )
    if lock:
        statement = statement.with_for_update(of=Task)
    rows = orm.execute_rows(cur, statement)
    return rows[0] if rows else None


def _lock_current_task(cur, source_system, source_id):
    locked = _current_task(cur, source_system, source_id, lock=True)
    # 等待 Task 锁前建立的语句快照可能仍含旧 Run 状态，锁内用新语句读取。
    return _current_task(cur, source_system, source_id) if locked else None


def _is_historical_job(current, existing_run, job_id):
    if not current or not current["last_run_id"]:
        return False
    if current["source_system"] == "registration_jobs" and str(current["source_id"]).isdigit():
        return int(current["source_id"]) > job_id
    # 原生重跑已经成为当前执行时，首次补入旧 Job 不能夺回 Task 归属。
    return not existing_run or (current["run_no"] or 0) > existing_run["run_no"]


def _other_live_source(cur, current, job, *, lock=False):
    """先普通读预判，Task 锁内才非等待复核，避免来源锁后再等待 Task。"""
    active = {'queued', 'running', 'cancelling', 'settling'}
    if (not current or current['source_system'] != 'registration_jobs'
            or current['source_id'] == str(job['id']) or not str(current['source_id']).isdigit()
            or current['status'] not in active or _common._status(job.get('status')) not in _common._TERMINAL_STATUSES):
        return None
    Job = MODELS['registration_jobs']
    statement = select(Job.status, Job.batch_id).where(Job.id == int(current['source_id']))
    rows = orm_facts.execute_rows(cur, statement.with_for_update(nowait=True) if lock else statement)
    if (rows and _common._status(rows[0]['status']) in _common._ACTIVE_RUN_STATUSES
            and str(rows[0]['batch_id'] or '').strip() != str(job.get('batch_id') or '').strip()):
        return rows[0]
    return None


def _upsert_registration_job(
    cur, job: dict, accounts_by_id: dict[int, dict], accounts_by_email: dict[str, dict], *, pending=None,
    stable_batch_id=None, cause_summary=None,
) -> int:
    job_id = int(job["id"])
    root_job_id = int(job.get("root_job_id") or job_id)
    task_type = _registration_task_type(job)
    task_source_id = f"{root_job_id}:{task_type}"
    account = None
    if job.get("account_id") is not None:
        account = accounts_by_id.get(int(job["account_id"]))
    if account is None and job.get("email"):
        account = accounts_by_email.get(str(job.get("email") or "").strip().lower())
    # 保持 Attempt → Batch → Task → Run 锁序。先锁住共享事实再预判来源，
    # 历史 Job 仅借用它的 ID，不能先更新后才发现自己已经过期。
    shared_attempt = orm.first(cur, Attempt, Attempt.source_root_job_id == root_job_id, lock=True)
    planned = _current_task(cur, "registration_chains", task_source_id)
    existing_run = orm.first(cur, Run, Run.source_system == 'registration_jobs', Run.source_id == str(job_id))
    other_live = _other_live_source(cur, planned, job)
    stale_callback = _is_historical_job(planned, existing_run, job_id) or other_live is not None
    existing_attempt_id = shared_attempt["id"] if shared_attempt else (planned or {}).get("attempt_id")
    if stale_callback and existing_attempt_id is not None:
        attempt_id = int(existing_attempt_id)
        state = shared_attempt or orm.first(cur, Attempt, Attempt.id == attempt_id) or _common._account_state(account)
    else:
        state = _upsert_attempt_state(cur, root_job_id=root_job_id, job=job, account=account, locked=shared_attempt)
        attempt_id = int(state["id"])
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
    if job.get("attempt_id") is None and _common._schema_name() == postgres_store.schema_name():
        Job = MODELS['registration_jobs']
        orm_facts.change(cur, Job, {'attempt_id': attempt_id}, Job.id == job_id, Job.attempt_id.is_(None))
    batch_id = stable_batch_id
    legacy_batch_id = str(job.get("batch_id") or "").strip()
    if legacy_batch_id and not stale_callback and batch_id is None:
        batch_id = _upsert_batch(
            cur,
            source_system="registration_batches",
            preserve_identity=bool(job.get("parent_job_id") or root_job_id != job_id),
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
    safe_run_summary = (cause_summary if cause_summary is not None else
                        _registration_run_cause_summary(cur, job_id, job_status=status))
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
    # 在原来的 Task → Run 锁序内确定有效来源。旧 Job 可以首次补入历史，
    # 但不能用到达顺序取代已经选中的新 Job。
    current = planned if stable_batch_id is not None else _lock_current_task(cur, source_system, task_source_id)
    if current != planned:
        raise ProjectionChanged("注册任务在来源判定后切换当前 Run")
    if other_live != _other_live_source(cur, current, job, lock=True):
        raise ProjectionChanged("当前另批活动来源在投影期间发生变化")
    expected_run_id = current["last_run_id"] if current else None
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
    changed = or_(*(getattr(Task, key).is_distinct_from(value) for key, value in changes.items()))
    if stale_callback:
        task_id = int(current["id"])
    else:
        statement = statement.on_conflict_do_update(
            index_elements=[Task.source_system, Task.source_id], set_={**changes, "updated_at": func.now()},
            where=Task.last_run_id.is_not_distinct_from(expected_run_id) & changed,
        ).returning(Task.id)
        written = orm.execute_rows(cur, statement)
        # 已经持锁复核的同一行可直接复用。首次插入冲突时必须重新定位当前 Run。
        if not written and not current:
            raise ProjectionChanged("注册任务当前 Run 已切换")
        task_id = int((written[0] if written else current)['id'])
        root = (current or {}).get("root_task_id")
        if task_type == "registration":
            if root is None:
                orm.change(cur, Task, {'root_task_id': Task.id}, Task.id == task_id, Task.root_task_id.is_(None))
            if state.get("root_task_id") != task_id:
                orm.change(cur, Attempt, {'root_task_id': task_id}, Attempt.id == attempt_id)
        elif root != (parent_task_id or task_id):
            orm.change(cur, Task, {'root_task_id': parent_task_id or task_id}, Task.id == task_id)
    run_no = max(1, int(job.get("retry_attempt") or 0) + 1)
    run_uuid = _common._uuid("run", f"registration_jobs:{job_id}")
    progress_steps = job.get("progress_steps") if isinstance(job.get("progress_steps"), dict) else {}
    if existing_run:
        run_no = existing_run["run_no"]
    elif stale_callback:
        used = {row["run_no"] for row in orm.rows(cur, Run, Run.task_id == task_id, fields=[Run.run_no])}
        while run_no in used:
            run_no += 1
    else:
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
    changes = {
        **{key: getattr(excluded, key) for key in ('task_id', 'status', 'progress_stage', 'progress_steps',
            'started_at', 'completed_at', 'duration_ms', 'error_category', 'error_code', 'error_message',
            'result_summary', 'log_file')},
        'run_no': Run.run_no if existing_run else excluded.run_no, 'data': Run.data.op('||')(excluded.data),
    }
    statement = statement.on_conflict_do_update(
        index_elements=[Run.source_system, Run.source_id], set_=changes,
        where=or_(*(getattr(Run, key).is_distinct_from(value) for key, value in changes.items())),
    ).returning(*columns(Run))
    written = orm.execute_rows(cur, statement)
    projected_run = written[0] if written else (
        existing_run if stable_batch_id is not None else
        orm.first(cur, Run, Run.source_system == 'registration_jobs', Run.source_id == str(job_id))
    )
    run_id = int(projected_run["id"])
    from core.storage.operations.projection_progress import project_pending_events

    project_pending_events(cur, job_id, task_id, run_id, task_type, pending or [],
                           progress_steps=progress_steps, updated_at=updated_at)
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
    # 稳定路径已持有同一 Task、Run 的锁并排除了原生 Run 和交接。
    if stable_batch_id is None and not stale_callback and not _refresh_registration_task_latest_run(
        cur, job=job, job_id=job_id, account=account, state=state, task_id=task_id,
        task_type=task_type, status=status, expected_run_id=expected_run_id, projected_id=run_id,
    ):
        raise ProjectionChanged("注册任务当前 Run 已切换")
    return task_id
