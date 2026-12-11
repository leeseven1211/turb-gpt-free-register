"""历史注册作业写入统一 Task 与 Run 的兼容投影。"""
from __future__ import annotations

from core.operations import run_log as task_run_log
from core.operations.stages import normalize_stage
from core.storage import postgres as postgres_store
from core.storage.operations import common as _common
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
    cur.execute(
        f"""SELECT checkpoint, remote_identity_state, remote_account_state,
                   local_account_state, target_status
              FROM {_common._table('registration_attempts')} WHERE id=%s""",
        (attempt_id,),
    )
    persisted_attempt = cur.fetchone()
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
        cur.execute(
            f"UPDATE {postgres_store.qualified('registration_jobs')} SET attempt_id=%s "
            "WHERE id=%s AND attempt_id IS NULL",
            (attempt_id, job_id),
        )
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
    cur.execute(
        f"""
        INSERT INTO {_common._table('operation_tasks')} (
            task_uuid, source_system, source_id, batch_id, parent_task_id, task_type,
            target_type, target_id, attempt_id, account_id, email_snapshot, requested_action,
            status, target_status, current_stage, next_actions, error_category, error_code,
            error_message, trigger, created_at, updated_at, completed_at, data
        ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s,%s,%s,%s,%s,%s,%s::jsonb)
        ON CONFLICT (source_system, source_id) DO UPDATE SET
            batch_id=COALESCE(EXCLUDED.batch_id, {_common._table('operation_tasks')}.batch_id),
            parent_task_id=COALESCE(EXCLUDED.parent_task_id, {_common._table('operation_tasks')}.parent_task_id),
            attempt_id=EXCLUDED.attempt_id,
            account_id=COALESCE(EXCLUDED.account_id, {_common._table('operation_tasks')}.account_id),
            email_snapshot=CASE WHEN EXCLUDED.email_snapshot <> '' THEN EXCLUDED.email_snapshot
                ELSE {_common._table('operation_tasks')}.email_snapshot END,
            status=EXCLUDED.status, target_status=EXCLUDED.target_status,
            current_stage=EXCLUDED.current_stage, next_actions=EXCLUDED.next_actions,
            error_category=EXCLUDED.error_category, error_code=EXCLUDED.error_code,
            error_message=EXCLUDED.error_message,
            updated_at=CASE WHEN
                {task_table}.batch_id IS DISTINCT FROM COALESCE(EXCLUDED.batch_id, {task_table}.batch_id)
                OR {task_table}.parent_task_id IS DISTINCT FROM COALESCE(EXCLUDED.parent_task_id, {task_table}.parent_task_id)
                OR {task_table}.attempt_id IS DISTINCT FROM EXCLUDED.attempt_id
                OR {task_table}.account_id IS DISTINCT FROM COALESCE(EXCLUDED.account_id, {task_table}.account_id)
                OR {task_table}.email_snapshot IS DISTINCT FROM CASE
                    WHEN EXCLUDED.email_snapshot <> '' THEN EXCLUDED.email_snapshot
                    ELSE {task_table}.email_snapshot
                END
                OR {task_table}.status IS DISTINCT FROM EXCLUDED.status
                OR {task_table}.target_status IS DISTINCT FROM EXCLUDED.target_status
                OR {task_table}.current_stage IS DISTINCT FROM EXCLUDED.current_stage
                OR {task_table}.next_actions IS DISTINCT FROM EXCLUDED.next_actions
                OR {task_table}.error_category IS DISTINCT FROM EXCLUDED.error_category
                OR {task_table}.error_code IS DISTINCT FROM EXCLUDED.error_code
                OR {task_table}.error_message IS DISTINCT FROM EXCLUDED.error_message
                OR {task_table}.completed_at IS DISTINCT FROM EXCLUDED.completed_at
                OR {task_table}.data IS DISTINCT FROM ({task_table}.data || EXCLUDED.data)
                THEN now() ELSE {task_table}.updated_at END,
            completed_at=EXCLUDED.completed_at,
            data={task_table}.data || EXCLUDED.data
        RETURNING id
        """,
        (
            task_uuid, source_system, task_source_id,
            batch_id, parent_task_id, task_type,
            "account" if task_type in {"codex_retry", "twofa_retry"} and account else "registration_attempt",
            int(account["id"]) if account and task_type in {"codex_retry", "twofa_retry"} else attempt_id,
            attempt_id, int(account["id"]) if account else None,
            str((account or {}).get("email") or job.get("email") or "")[:320], task_type,
            status, state["target_status"], normalize_stage(job.get("progress_stage")), _common._json(next_actions),
            error_category, error_code, error_message,
            "manual_retry" if job.get("parent_job_id") else "manual",
            created_at, updated_at, completed_at,
            _common._json(projection_data),
        ),
    )
    task_id = int(cur.fetchone()["id"])
    if task_type == "registration":
        cur.execute(
            f"UPDATE {_common._table('operation_tasks')} SET root_task_id=id WHERE id=%s AND root_task_id IS NULL",
            (task_id,),
        )
        cur.execute(
            f"UPDATE {_common._table('registration_attempts')} SET root_task_id=%s WHERE id=%s",
            (task_id, attempt_id),
        )
    else:
        root_task_id = parent_task_id or task_id
        cur.execute(
            f"UPDATE {_common._table('operation_tasks')} SET root_task_id=%s WHERE id=%s",
            (root_task_id, task_id),
        )
    retry_attempt = int(job.get("retry_attempt") or 0)
    run_no = max(1, retry_attempt + 1)
    run_uuid = _common._uuid("run", f"registration_jobs:{job_id}")
    progress_steps = job.get("progress_steps") if isinstance(job.get("progress_steps"), dict) else {}
    cur.execute(
        f"SELECT * FROM {_common._table('operation_runs')} WHERE source_system='registration_jobs' AND source_id=%s",
        (str(job_id),),
    )
    existing_run = cur.fetchone()
    if existing_run:
        run_no_clause = "run_no=operation_runs.run_no,"
    else:
        cur.execute(f"SELECT COALESCE(MAX(run_no),0)+1 AS n FROM {_common._table('operation_runs')} WHERE task_id=%s", (task_id,))
        run_no = max(run_no, int(cur.fetchone()["n"]))
        run_no_clause = "run_no=EXCLUDED.run_no,"
    run_log_file = str(job.get("log_file") or "").strip() or task_run_log.build_path(
        task_uuid=task_uuid, run_no=run_no, run_uuid=run_uuid,
    )
    cur.execute(
        f"""
        INSERT INTO {_common._table('operation_runs')} (
            run_uuid, task_id, run_no, source_system, source_id, status, execution_id,
            progress_stage, progress_steps, started_at, completed_at, duration_ms,
            error_category, error_code, error_message, result_summary, log_file, created_at, data
        ) VALUES (%s,%s,%s,'registration_jobs',%s,%s,%s,%s,%s::jsonb,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s,%s::jsonb)
        ON CONFLICT (source_system, source_id) DO UPDATE SET
            task_id=EXCLUDED.task_id, {run_no_clause} status=EXCLUDED.status,
            progress_stage=EXCLUDED.progress_stage, progress_steps=EXCLUDED.progress_steps,
            started_at=EXCLUDED.started_at, completed_at=EXCLUDED.completed_at,
            duration_ms=EXCLUDED.duration_ms, error_category=EXCLUDED.error_category,
            error_code=EXCLUDED.error_code, error_message=EXCLUDED.error_message,
            result_summary=EXCLUDED.result_summary, log_file=EXCLUDED.log_file,
            data={_common._table('operation_runs')}.data || EXCLUDED.data
        RETURNING *
        """,
        (
            run_uuid, task_id, run_no, str(job_id), status,
            str(job.get("job_uuid") or "") or None, normalize_stage(job.get("progress_stage")),
            _common._json(progress_steps), started_at, completed_at,
            _common._duration(started_at, completed_at), error_category, error_code,
            error_message, _common._json({
                "account_id": (account or {}).get("id"),
                "retry_action": job.get("retry_action"),
                **safe_run_summary,
            }),
            run_log_file, created_at,
            _common._json({
                "legacy_job_id": job_id,
                "parent_job_id": job.get("parent_job_id"),
                "route_attempt_no": max(1, int(job.get("route_attempt_no") or 1)),
                "selected_route_attempt_no": max(1, int(job.get("route_attempt_no") or 1)),
                "route_attempts": job.get("route_attempts") or [],
                "failure_stage": job.get("failure_stage"),
                **({"config_snapshot": dict(job["config_snapshot"])} if isinstance(job.get("config_snapshot"), dict) else {}),
            }),
        ),
    )
    projected_run = dict(cur.fetchone())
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
