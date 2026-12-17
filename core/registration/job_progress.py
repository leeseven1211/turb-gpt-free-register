"""注册 Attempt 与 Run 上下文、步骤推进和进度上报。"""

import logging
import os
import uuid

from core import db
from datetime import datetime

logger = logging.getLogger("core.registration_service")


# 进度只转换为原 Attempt 的单向检查点。
_PROGRESS_CHECKPOINTS = {
    ("email", "success"): "email_claimed",
    ("auth_redirect", "running"): "auth_started",
    ("auth_redirect", "success"): "auth_started",
    # running 只表示进入密码阶段；密码输入完成后的 prepared/started 事实由
    # password_auth 的回调持久化。这里提前推进到 request_started 会把“页面已
    # 进入”误报成“请求已发出”。
    ("password", "running"): "auth_started",
    ("password", "success"): "password_confirmed",
    ("login_password", "running"): "auth_started",
    ("login_password", "success"): "password_confirmed",
    ("email_otp", "running"): "otp_started",
    ("email_otp", "success"): "otp_confirmed",
    ("profile", "running"): "account_request_started",
    ("profile", "success"): "account_confirmed",
    ("token", "success"): "token_obtained",
}


def _ensure_registration_run_context(job: dict | None) -> dict | None:
    """Bind the current worker to B's Attempt/Run when the job carries it.

    Older unit tests and CLI callers use lightweight job dictionaries without
    ``attempt_id``.  Those callers retain the old behavior and do not trigger a
    database import.  Real jobs created by ``core.storage.registration.jobs`` always carry
    the field and therefore get durable lifecycle facts.
    """
    from core.registration import service

    if not isinstance(job, dict) or "attempt_id" not in job:
        return None
    job_id = getattr(service._THREAD_CTX, "job_id", None)
    if not job_id:
        return None
    try:
        from core.storage import registration

        attempt_id = job.get("attempt_id")
        attempt = (
            registration.get_attempt(int(attempt_id))
            if attempt_id is not None
            else registration.ensure_attempt_for_job(int(job_id))
        )
        if not attempt:
            attempt = registration.ensure_attempt_for_job(int(job_id))
        attempt_id = int(attempt["id"])
        execution_id = str(job.get("execution_id") or uuid.uuid4())
        run = registration.start_run(
            attempt_id,
            job_id=int(job_id),
            action_type=str(job.get("job_type") or job.get("action_type") or "registration"),
            execution_id=execution_id,
            worker_pid=os.getpid(),
            initial_status="running",
            started_at=datetime.now().astimezone(),
        )
        service._THREAD_CTX.attempt_id = attempt_id
        service._THREAD_CTX.run_id = int(run["id"]) if run.get("id") is not None else None
        service._THREAD_CTX.execution_id = execution_id
        context = {"attempt_id": attempt_id, "run_id": getattr(service._THREAD_CTX, "run_id", None), "execution_id": execution_id}
        try:
            from core.registration import debug as registration_debug

            registration_debug.update_current_context(**context)
        except Exception:
            logger.exception("[Job %s] 同步注册调试上下文失败；注册流程继续执行", job_id)
        return context
    except Exception:
        # Storage availability must not turn compatibility/test jobs into a
        # second failure path.  The job's legacy lifecycle remains authoritative
        # until the next worker/recovery pass can persist the B facts.
        logger.exception("[Job %s] 绑定 RegistrationAttempt/Run 失败，沿用旧任务生命周期", job_id)
        return None


def _bind_progress_route_context(route_attempt_no: int | None) -> None:
    """固定当前线路上下文，并在换线时丢弃旧阶段实例。"""
    from core.registration import service

    try:
        route_no = max(1, int(route_attempt_no or 1))
    except (TypeError, ValueError):
        route_no = 1
    previous = getattr(service._THREAD_CTX, "route_attempt_no", None)
    if previous is not None and int(previous) != route_no:
        service._THREAD_CTX.step_instances = {}
    service._THREAD_CTX.route_attempt_no = route_no
    if not isinstance(getattr(service._THREAD_CTX, "step_instances", None), dict):
        service._THREAD_CTX.step_instances = {}
    service._THREAD_CTX.progress_context = {
        "route_attempt_no": route_no,
        "operation_run_id": getattr(service._THREAD_CTX, "operation_run_id", None),
    }


def _progress_step_instance(stage: str, state: str) -> str:
    """同一阶段生命周期复用实例，重新进入阶段才创建新实例。"""
    from core.registration import service

    stage_key = str(stage or "event").strip().lower()
    state_key = str(state or "running").strip().lower()
    instances = getattr(service._THREAD_CTX, "step_instances", None)
    if not isinstance(instances, dict):
        instances = {}
        service._THREAD_CTX.step_instances = instances
    current = instances.get(stage_key)
    terminal_states = {"success", "failed", "skipped", "stopped"}
    if not current or (state_key == "running" and current.get("state") in terminal_states):
        current = {"id": uuid.uuid4().hex, "state": state_key}
        instances[stage_key] = current
    else:
        current["state"] = state_key
    return str(current["id"])


def _resolve_progress_context(service, stage: str, state: str) -> tuple[int | None, int | None, str | None]:
    fixed = getattr(service._THREAD_CTX, "progress_context", None)
    fixed = fixed if isinstance(fixed, dict) else {}
    route_no = fixed.get("route_attempt_no")
    if route_no is None:
        route_no = getattr(service._THREAD_CTX, "route_attempt_no", None)
    operation_run_id = fixed.get("operation_run_id")
    if operation_run_id is None:
        operation_run_id = getattr(service._THREAD_CTX, "operation_run_id", None)
    step_instance_id = None if route_no is None else service._progress_step_instance(stage, state)
    return route_no, operation_run_id, step_instance_id


def _advance_checkpoint_fields(
    attempt_id: int | None, checkpoint: str | None, *,
    run_id: int | None, job_id: int | None, execution_id: str | None,
    stage: str, state: str, detail: str | None,
) -> None:
    if attempt_id is None or checkpoint is None:
        return
    try:
        from core.storage import registration

        registration.advance_checkpoint(
            int(attempt_id), checkpoint, run_id=run_id,
            job_id=job_id, execution_id=execution_id, message=detail,
        )
    except Exception:
        # 检查点是补充审计事实；瞬时存储异常只打日志，不覆盖主流程状态。
        logger.exception("[Job %s] 写入 Registration checkpoint 失败: %s/%s", job_id, stage, state)


def _execute_progress_write(item, *, sync_projection: bool = True) -> None:
    """执行单条进度落库及可选检查点推进，供同步与异步队列共用。"""
    kwargs = {} if sync_projection else {"sync_projection": False}
    if item.route_attempt_no is not None:
        kwargs.update(
            route_attempt_no=int(item.route_attempt_no),
            step_instance_id=item.step_instance_id,
            operation_run_id=item.operation_run_id,
        )
    db.update_job_progress(int(item.job_id), item.stage, state=item.state, detail=item.detail, **kwargs)
    _advance_checkpoint_fields(
        item.attempt_id, item.checkpoint,
        run_id=item.run_id, job_id=int(item.job_id), execution_id=item.execution_id,
        stage=item.stage, state=item.state, detail=item.detail,
    )


def _persist_job_progress(
    job_id: int,
    stage: str,
    state: str = "running",
    detail: str | None = None,
    *,
    route_attempt_no: int | None = None,
    operation_run_id: int | None = None,
    step_instance_id: str | None = None,
    sync: bool = False,
) -> None:
    """统一把不可变 Run/线路/步骤实例上下文写入进度事件。"""
    from core.registration import progress_async, service

    ctx_route_no, ctx_run_id, ctx_step = _resolve_progress_context(service, stage, state)
    route_no = route_attempt_no if route_attempt_no is not None else ctx_route_no
    operation_run_id = operation_run_id if operation_run_id is not None else ctx_run_id
    if route_no is not None and step_instance_id is None:
        step_instance_id = ctx_step if route_no == ctx_route_no else service._progress_step_instance(stage, state)
    item = progress_async._ProgressItem(
        job_id=int(job_id), stage=stage, state=state, detail=detail,
        route_attempt_no=int(route_no) if route_no is not None else None,
        operation_run_id=operation_run_id, step_instance_id=step_instance_id,
    )
    if not sync and progress_async.is_job_async(int(job_id)) and progress_async.enqueue_progress(item):
        return
    _execute_progress_write(item)


def _advance_registration_checkpoint(stage: str, state: str, detail: str | None = None) -> None:
    from core.registration import service

    checkpoint = _PROGRESS_CHECKPOINTS.get((str(stage or "").strip().lower(), str(state or "").strip().lower()))
    _advance_checkpoint_fields(
        getattr(service._THREAD_CTX, "attempt_id", None), checkpoint,
        run_id=getattr(service._THREAD_CTX, "run_id", None),
        job_id=getattr(service._THREAD_CTX, "job_id", None),
        execution_id=getattr(service._THREAD_CTX, "execution_id", None),
        stage=stage, state=state, detail=detail,
    )


def report_job_progress(stage: str, state: str = "running", detail: str | None = None) -> None:
    """注册驱动调用的轻量进度上报；CLI 场景没有 job_id 时自动忽略。"""
    from core.registration import progress_async, service

    job_id = getattr(service._THREAD_CTX, "job_id", None)
    if not job_id:
        _advance_registration_checkpoint(stage, state, detail)
        return
    jid = int(job_id)
    try:
        from core.registration import debug as registration_debug

        registration_debug.update_current_stage(stage, state=state, detail=detail)
    except Exception:
        logger.exception("[Job %s] 写入调试阶段标记失败: stage=%s state=%s", jid, stage, state)
    if progress_async.is_job_async(jid):
        if progress_async.should_skip_progress_write(stage, state):
            return
        route_no, operation_run_id, step_instance_id = _resolve_progress_context(service, stage, state)
        checkpoint = _PROGRESS_CHECKPOINTS.get((str(stage or "").strip().lower(), str(state or "").strip().lower()))
        attempt_id = getattr(service._THREAD_CTX, "attempt_id", None)
        item = progress_async._ProgressItem(
            job_id=jid, stage=stage, state=state, detail=detail,
            route_attempt_no=int(route_no) if route_no is not None else None,
            operation_run_id=operation_run_id, step_instance_id=step_instance_id,
            attempt_id=int(attempt_id) if attempt_id is not None and checkpoint is not None else None,
            run_id=getattr(service._THREAD_CTX, "run_id", None) if checkpoint is not None else None,
            execution_id=getattr(service._THREAD_CTX, "execution_id", None) if checkpoint is not None else None,
            checkpoint=checkpoint,
        )
        if progress_async.enqueue_progress(item):
            return
    try:
        service._persist_job_progress(jid, stage, state=state, detail=detail)
    except Exception:
        logger.exception("[Job %s] 写入进度失败: stage=%s state=%s", jid, stage, state)
    _advance_registration_checkpoint(stage, state, detail)


def report_job_otp_evidence(
    *,
    request_kind: str | None = None,
    ui_ack: str | None = None,
    detail: str | None = None,
    failure_code: str | None = None,
) -> None:
    """Persist only redacted OTP delivery evidence for the active job."""
    from core.registration import service

    job_id = getattr(service._THREAD_CTX, "job_id", None)
    if not job_id:
        return
    try:
        db.record_job_otp_evidence(
            int(job_id),
            request_kind=request_kind,
            ui_ack=ui_ack,
            detail=detail,
            failure_code=failure_code,
        )
    except Exception:
        logger.exception("[Job %s] 写入 OTP 证据失败", job_id)


def report_registered_account(account_id: int) -> None:
    """注册主体一旦落库，立即把账号绑定到当前任务。

    2FA、Codex 或 WebUI 进程随后中断时，启动恢复逻辑仍能定位并保留这个账号。
    CLI 场景没有 job_id 时自动忽略。
    """
    from core.registration import service

    job_id = getattr(service._THREAD_CTX, "job_id", None)
    if not job_id:
        return
    try:
        db.update_job(int(job_id), account_id=int(account_id))
    except Exception:
        logger.exception("[Job %s] 绑定注册账号失败: account_id=%s", job_id, account_id)
