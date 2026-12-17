"""同一注册执行的局部进度投影，事务、版本复核和待办确认均由调用方负责。"""
from __future__ import annotations

from sqlalchemy import func, select, update

from core.operations.stages import normalize_stage
from core.storage import postgres
from core.storage.operations import common
from core.storage.operations.projection_registration_attempt import _registration_task_type
from core.storage.operations.projection_registration_run import registration_progress_events
from core.storage.operations.projection_event_writer import write_events
from core.storage.orm.operation_commands import operation_session
from core.storage.orm.operation_entities import OperationBatch as Batch, OperationRun as Run, OperationTask as Task
from core.storage.orm.record_entities import AccountIdentity as Account
from core.storage.orm.registration_entities import RegistrationFact as Attempt, RegistrationRun as SourceRun


def project_pending_events(cur, job_id: int, task_id: int, run_id: int, task_type: str, pending: list[dict],
                           *, progress_steps=None, updated_at=None) -> None:
    """先按待办顺序补事件，保留换线后已经不在 Job 快照里的转换。"""
    steps = []
    for row in pending:
        payload = row["payload"]
        for item in payload.get("transitions", [payload]):
            if "transition" in item:
                steps.append((item["stage"], item["transition"]))
    scope = dict(job_id=job_id, task_id=task_id, run_id=run_id, task_type=task_type)
    events = registration_progress_events(**scope, progress_steps=steps, updated_at=None)
    if progress_steps:
        events.extend(registration_progress_events(**scope, progress_steps=progress_steps, updated_at=updated_at))
    write_events(cur, events)


def _local_change(row, job_id, route):
    if row.get("kind", "job") != "job" or row.get("source_id", job_id) != job_id:
        return False
    payload = row.get("payload")
    if payload == {"metadata": True}:
        return True
    if not isinstance(payload, dict) or set(payload) != {"stage", "transition"}:
        return False
    step = payload["transition"]
    return bool(
        payload["stage"] and isinstance(step, dict) and step.get("transition_id")
        and step.get("route_attempt_no") == route
    )


def _bound_account(session, job):
    """按完整同步的优先级复核账号。只读投影所需列，不加载会话或令牌内容。"""
    if job.get("account_id") is not None:
        condition = Account.id == int(job["account_id"])
    elif job.get("email"):
        condition = func.lower(Account.email) == func.lower(job["email"])
    else:
        return None
    statement = select(
        Account.id, Account.email, Account.deactivated, Account.account_has_access_token,
        Account.data["extra_json"].label("extra_json"),
    ).where(condition).order_by(Account.id.desc()).limit(1)
    return session.execute(statement).mappings().first()


def _same_target(job, task, account, task_type):
    account_id = account["id"] if account else None
    if job.get("account_id") is not None and account_id != int(job["account_id"]):
        return False
    if account_id != task["account_id"] or account_id != task["attempt_account"]:
        return False
    email = str((account or {}).get("email") or job.get("email") or "")[:320]
    if task["email_snapshot"] != email or task["attempt_email"] != email:
        return False
    target = ("registration_attempt", task["attempt_id"])
    if account and task_type in {"codex_retry", "twofa_retry"}:
        target = ("account", account_id)
    if (task["target_type"], task["target_id"]) != target:
        return False
    if account:
        state = common._account_state({
            "deactivated": account["deactivated"], "extra_json": account["extra_json"],
            "access_token": "present" if account["account_has_access_token"] else None,
        })
        checkpoints = common._REGISTRATION_CHECKPOINTS
        if task["checkpoint"] not in checkpoints or checkpoints.index(task["checkpoint"]) < checkpoints.index(state["checkpoint"]):
            return False
        if task["target_status"] not in {state["target_status"], "deactivated", "request_unknown"}:
            return False
    return True


def _lock_task(session, job, task_type, status):
    root_id = int(job.get("root_job_id") or job["id"])
    batch_key = str(job.get("batch_id") or "").strip()
    statement = select(
        Task.id, Task.last_run_id, Task.current_stage, Task.data, Task.email_snapshot, Task.account_id,
        Task.attempt_id, Task.target_status, Task.target_id, Task.target_type,
        Task.error_category, Task.error_code, Task.error_message,
        Attempt.checkpoint, Attempt.email_snapshot.label("attempt_email"), Attempt.account_id.label("attempt_account"),
        Attempt.active_execution_id, SourceRun.execution_id.label("execution_id"),
        SourceRun.attempt_id.label("source_attempt"), SourceRun.status.label("source_status"),
    ).select_from(Task).join(Attempt, Attempt.id == Task.attempt_id).outerjoin(
        SourceRun, SourceRun.job_id == int(job["id"]),
    ).where(
        Task.source_system == "registration_chains", Task.source_id == f"{root_id}:{task_type}",
        Task.task_type == task_type, Task.status == status, Task.completed_at.is_(None),
        Task.last_run_id.is_not(None), Task.attempt_id == int(job["attempt_id"]),
        Attempt.source_root_job_id == root_id, Attempt.target_status == Task.target_status,
    )
    if batch_key:
        statement = statement.join(Batch, Batch.id == Task.batch_id).where(
            Batch.source_system == "registration_batches", Batch.source_id == batch_key,
        )
    else:
        statement = statement.where(Task.batch_id.is_(None))
    return session.execute(statement.with_for_update(of=Task, skip_locked=True)).mappings().first()


def _same_execution(job, task):
    if task["source_attempt"] is not None and (
        task["source_attempt"] != task["attempt_id"] or task["source_status"] not in {"queued", "running"}
    ):
        return False
    identities = {value for value in (job.get("execution_id"), task["execution_id"], task["active_execution_id"]) if value}
    return len(identities) <= 1


def _lock_run(session, job, task, status):
    statement = select(
        Run.id, Run.data, Run.progress_stage, Run.progress_steps, Run.error_category, Run.error_code, Run.error_message,
    ).where(
        Run.id == task["last_run_id"], Run.task_id == task["id"], Run.source_system == "registration_jobs",
        Run.source_id == str(job["id"]), Run.execution_id == str(job["job_uuid"]), Run.status == status,
        Run.cancel_requested_at.is_(None), Run.completed_at.is_(None),
        Run.started_at == common._legacy_registration_timestamp(job.get("started_at")),
    ).with_for_update(of=Run, skip_locked=True)
    return session.execute(statement).mappings().first()


def _same_context(job, route, task, run):
    task_data = task["data"] or {}
    run_data = run["data"] or {}
    if task_data.get("latest_legacy_job_id") != job["id"] or run_data.get("legacy_job_id") != job["id"]:
        return False
    if run_data.get("completion_handoff") or task_data.get("completion_handoff"):
        return False
    config = job.get("config_snapshot")
    snapshot = common._scrub({"config_snapshot": config})["config_snapshot"] if isinstance(config, dict) else None
    return all(
        data.get("route_attempt_no") == route and data.get("selected_route_attempt_no") == route
        and data.get("config_snapshot") == snapshot for data in (task_data, run_data)
    )


def try_project_progress(cur, job: dict, pending: list[dict]) -> bool:
    """失败须先回滚再重定位。禁止持 Task 或 Run 锁升级到完整投影。"""
    status = common._status(job.get("status"))
    if (not pending or not job.get("attempt_id") or not job.get("job_uuid") or status not in {"queued", "running"}
            or job.get("completed_at") or common._schema_name() != postgres.schema_name()):
        return False
    route = max(1, int(job.get("route_attempt_no") or 1))
    if not all(_local_change(row, job["id"], route) for row in pending):
        return False
    task_type = _registration_task_type(job)
    stage = normalize_stage(job.get("progress_stage"))
    steps = common._scrub(job.get("progress_steps") or {})
    # 换线原因可一直保留到下一次状态写入，按当前阶段沿用完整投影的错误分类。
    error_fields = ("error_category", "error_code", "error_message")
    errors = dict(zip(error_fields, common._error_fields(
        job.get("error_message"), stage=str(job.get("progress_stage") or ""), task_type=task_type,
        result_summary={}, task_status=status,
    )))
    with operation_session(cur.connection) as session:
        # 仅 Task 和当前 Run 非阻塞加锁，关联表使用普通快照读。
        account = _bound_account(session, job)
        task = _lock_task(session, job, task_type, status)
        if not task or not _same_execution(job, task) or not _same_target(job, task, account, task_type):
            return False
        run = _lock_run(session, job, task, status)
        if not run or not _same_context(job, route, task, run):
            return False
        run_changed = run["progress_stage"] != stage or run["progress_steps"] != steps or any(
            run[key] != value for key, value in errors.items()
        )
        task_changed = task["current_stage"] != stage or any(task[key] != value for key, value in errors.items())
        if not any("transition" in row["payload"] for row in pending):
            return not run_changed and not task_changed
        if task_changed:
            session.execute(update(Task).where(
                Task.id == task["id"], Task.last_run_id == run["id"],
            ).values(current_stage=stage, updated_at=func.now(), **errors))
        if run_changed:
            session.execute(update(Run).where(
                Run.id == run["id"], Run.task_id == task["id"],
            ).values(progress_stage=stage, progress_steps=steps, **errors))
    project_pending_events(cur, job["id"], task["id"], run["id"], task_type, pending)
    return True
