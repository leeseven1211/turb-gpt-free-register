# -*- coding: utf-8 -*-
"""注册任务（``registration_jobs``）领域仓储实现。"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
import logging
import time
import uuid
from datetime import datetime
from typing import Any, Iterable, Mapping

from core.operations import run_log as task_run_log
from core.storage import postgres as postgres_store, records as record_store
from core.storage._common import _LOCK, job_lock, _now, _now_utc
from core.storage.accounts.repository import _decorate_account
from core.storage.task_query_context import readonly_task_query

logger = logging.getLogger(__name__)
_RETRY_ACCOUNT_PROJECTION: ContextVar[bool] = ContextVar("_RETRY_ACCOUNT_PROJECTION", default=False)
_RETRY_ROOT_JOBS: ContextVar[Mapping[int, dict] | None] = ContextVar("_RETRY_ROOT_JOBS", default=None)


@contextmanager
def retry_account_projection(*, roots_by_id: Mapping[int, dict] | None = None):
    """在列表重试投影期间启用极窄账号读取并复用预取根任务，保持 get_accounts_for_jobs 外部签名不变。"""
    token = _RETRY_ACCOUNT_PROJECTION.set(True)
    roots_token = _RETRY_ROOT_JOBS.set(roots_by_id)
    try:
        yield
    finally:
        _RETRY_ROOT_JOBS.reset(roots_token)
        _RETRY_ACCOUNT_PROJECTION.reset(token)

JOB_PROGRESS_STAGES = (
    ("network", "分配网络"),
    ("email", "准备邮箱"),
    ("browser", "启动浏览器"),
    ("page", "打开注册页"),
    ("submit_email", "提交邮箱"),
    ("auth_redirect", "认证跳转"),
    ("login_password", "账号密码"),
    ("email_otp", "邮箱验证码"),
    ("profile", "填写资料"),
    ("token", "获取 Token"),
    ("codex", "Codex 授权"),
    ("twofa", "设置 2FA"),
    ("plan_check", "查套餐"),
    ("complete", "完成"),
)
_JOB_PROGRESS_KEYS = tuple(key for key, _label in JOB_PROGRESS_STAGES)
_JOB_PROGRESS_STATES = {"pending", "running", "success", "failed", "skipped", "stopped"}


def _registration_now() -> str:
    """延迟委托 ``db_legacy._registration_now``，保持测试 monkeypatch 兼容。"""
    from core.storage import db_legacy

    return db_legacy._registration_now()


def _sync_operation_job(job_id: int) -> None:
    """延迟委托 ``db_legacy._sync_operation_job``，保持测试 monkeypatch 兼容。"""
    from core.storage import db_legacy

    db_legacy._sync_operation_job(job_id)


def _ensure_registration_attempt_job(row: dict) -> None:
    """延迟委托 ``db_legacy._ensure_registration_attempt_job``，保持测试 monkeypatch 兼容。"""
    from core.storage import db_legacy

    db_legacy._ensure_registration_attempt_job(row)


def _patch_job(job_id: int, changes: dict) -> bool:
    """延迟委托 ``db_legacy._patch_job``，保持测试 monkeypatch 兼容。"""
    from core.storage import db_legacy

    return db_legacy._patch_job(job_id, changes)


def _new_job_row(
    *,
    email_source: str,
    job_type: str = "registration",
    parent_job_id: int | None = None,
    root_job_id: int | None = None,
    retry_attempt: int = 0,
    retry_action: str | None = None,
    email: str | None = None,
    account_id: int | None = None,
    batch_id: str | None = None,
    batch_index: int | None = None,
    batch_size: int | None = None,
    batch_workers: int | None = None,
    data: dict | None = None,
) -> dict:
    job_uuid = str(uuid.uuid4())
    log_file = task_run_log.build_path(
        task_uuid=job_uuid,
        run_no=max(1, int(retry_attempt or 0) + 1),
        run_uuid=job_uuid,
    )
    task_run_log.resolve_path(log_file, for_write=True).parent.mkdir(parents=True, exist_ok=True)
    return {
        "job_uuid": job_uuid,
        "job_type": job_type,
        "parent_job_id": parent_job_id,
        "root_job_id": root_job_id,
        "retry_attempt": int(retry_attempt or 0),
        "retry_action": retry_action,
        "email_source": email_source,
        "batch_id": str(batch_id or job_uuid),
        "batch_index": int(batch_index or 1),
        "batch_size": int(batch_size or 1),
        "batch_workers": int(batch_workers or 1),
        "email": email,
        "status": "pending",
        "error_message": None,
        "log_file": log_file,
        "started_at": None,
        "completed_at": None,
        "account_id": account_id,
        "progress_stage": None,
        "progress_updated_at": None,
        "progress_steps": {},
        "data": dict(data or {}),
        "proxy_provider": None,
        "proxy_status": None,
        "proxy_endpoint": None,
        "proxy_exit_ip": None,
        "proxy_region": None,
        "proxy_acquired_at": None,
        "proxy_expires_at": None,
        "created_at": _now_utc(),
    }


def create_job(
    email_source: str,
    *,
    batch_id: str | None = None,
    batch_index: int | None = None,
    batch_size: int | None = None,
    batch_workers: int | None = None,
    data: dict | None = None,
) -> dict:
    """创建一个首次执行的 pending 注册任务。"""
    from core.storage import registration

    registration.init()
    row = _new_job_row(
        email_source=email_source,
        batch_id=batch_id,
        batch_index=batch_index,
        batch_size=batch_size,
        batch_workers=batch_workers,
        data=data,
    )
    with record_store.transaction() as conn:
        row["id"] = record_store.insert_row(record_store.JOBS, row, conn=conn)
    _ensure_registration_attempt_job(row)
    _sync_operation_job(int(row["id"]))
    return dict(row)


def create_retry_job(
    source_job_id: int,
    *,
    job_type: str,
    email_source: str,
    email: str | None = None,
    account_id: int | None = None,
    batch_id: str | None = None,
    batch_index: int | None = None,
    batch_size: int | None = None,
    batch_workers: int | None = None,
    data: dict | None = None,
) -> tuple[dict, bool]:
    """原子创建重试子任务；同一任务链已有活跃任务时直接复用。"""
    from core.storage import registration

    registration.init()
    source_id = int(source_job_id)
    row: dict | None = None
    with record_store.transaction() as conn:
        source = record_store.get_row(record_store.JOBS, source_id, conn=conn)
        if source is None:
            raise LookupError("任务不存在")
        root_id = int(source.get("root_job_id") or source_id)

        # 只有 retry 创建者需要串行化；事务级 advisory lock 跨进程有效，且不会
        # 把所有任务写入都退化为一个全局锁。拿锁后必须重新读取 source/active，
        # 因为等待期间另一个进程可能已经创建了子任务。
        record_store.advisory_xact_lock(conn, f"registration-retry:{root_id}")
        source = record_store.get_row(record_store.JOBS, source_id, conn=conn)
        if source is None:
            raise LookupError("任务不存在")
        if source.get("status") not in (
            "success", "failed", "partial_success", "stopped", "cancelled", "interrupted",
            "request_unknown", "manual_reconcile",
        ):
            raise ValueError(f"当前状态不支持重试：{source.get('status')}")

        active_states = ("pending", "running", "stopping")
        placeholders = ", ".join("%s" for _ in active_states)
        active_rows = record_store.list_rows(
            record_store.JOBS,
            where=f'id <> %s AND "root_job_id" = %s AND "status" IN ({placeholders})',
            params=(source_id, root_id, *active_states),
            order_by="id",
            limit=1,
            conn=conn,
        )
        active = active_rows[0] if active_rows else None
        if active is not None:
            if active.get("job_type", "registration") != job_type:
                raise ValueError(f"已有其他类型重试任务 #{active.get('id')} 在排队或运行中")
            return dict(active), False

        history_rows = record_store.list_rows(
            record_store.JOBS,
            where='id = %s OR "root_job_id" = %s',
            params=(root_id, root_id),
            order_by="id",
            conn=conn,
        )
        attempts = []
        for item in history_rows:
            try:
                attempts.append(int(item.get("retry_attempt") or 0))
            except (TypeError, ValueError):
                continue
        row = _new_job_row(
            email_source=email_source,
            job_type=job_type,
            parent_job_id=source_id,
            root_job_id=root_id,
            retry_attempt=(max(attempts) if attempts else 0) + 1,
            retry_action={
                "codex_retry": "codex",
                "twofa_retry": "twofa",
                "registration_resume": "registration_resume",
            }.get(job_type, "registration"),
            email=email,
            account_id=account_id,
            batch_id=batch_id,
            batch_index=batch_index,
            batch_size=batch_size,
            batch_workers=batch_workers,
            data=data,
        )
        row["id"] = record_store.insert_row(record_store.JOBS, row, conn=conn)

    _ensure_registration_attempt_job(row)
    _sync_operation_job(int(row["id"]))
    return dict(row), True


def update_job(
    job_id: int,
    *,
    status: str | None = None,
    email: str | None = None,
    error: str | None = None,
    started_at: str | None = None,
    completed_at: str | None = None,
    account_id: int | None = None,
    proxy_provider: str | None = None,
    proxy_status: str | None = None,
    proxy_endpoint: str | None = None,
    proxy_exit_ip: str | None = None,
    proxy_region: str | None = None,
    proxy_acquired_at: str | None = None,
    proxy_expires_at: str | None = None,
) -> None:
    changes = {
        key: value
        for key, value in {
            "status": status,
            "email": email,
            "error_message": error,
            "started_at": started_at,
            "completed_at": completed_at,
            "account_id": account_id,
            "proxy_provider": proxy_provider,
            "proxy_status": proxy_status,
            "proxy_endpoint": proxy_endpoint,
            "proxy_exit_ip": proxy_exit_ip,
            "proxy_region": proxy_region,
            "proxy_acquired_at": proxy_acquired_at,
            "proxy_expires_at": proxy_expires_at,
        }.items()
        if value is not None
    }
    if changes:
        # 任务状态和进度由多个线程同时更新，不能再用全量快照写回；否则停止请求
        # 可能刚写入 stopping，就被另一个线程的旧快照覆盖回 running。
        _patch_job(job_id, changes)


def _cancel_queued_registration_runs(conn, job_ids: Iterable[int], *, completed_at: str, error_message: str) -> None:
    """在取消 Job 的事务内收口尚未开始的 RegistrationRun。"""
    ids = [int(job_id) for job_id in job_ids]
    if not ids:
        return
    with conn.cursor() as cur:
        cur.execute(
            f"""
            UPDATE {postgres_store.qualified('registration_runs')}
               SET status='cancelled', completed_at=%s, heartbeat_at=%s,
                   error_message=%s
             WHERE job_id = ANY(%s) AND status='queued'
            """,
            (completed_at, completed_at, error_message, ids),
        )


def transition_job_status(
    job_id: int,
    from_statuses: tuple[str, ...] | list[str] | set[str],
    to_status: str,
    **changes,
) -> bool:
    """只在当前状态仍属于 from_statuses 时完成一次状态转换。"""
    allowed = tuple(str(item) for item in from_statuses if str(item))
    if not allowed:
        return False
    placeholders = ", ".join("%s" for _ in allowed)
    changes = dict(changes)
    changes["status"] = str(to_status)
    pending_cancel = to_status == "cancelled" and set(allowed) == {"pending"}
    if pending_cancel:
        completed_at = changes.get("completed_at") or _registration_now()
        changes["completed_at"] = completed_at
        with record_store.transaction() as conn:
            changed = record_store.claim_row(
                record_store.JOBS,
                int(job_id),
                changes=changes,
                guard=f'"status" IN ({placeholders})',
                guard_params=allowed,
                conn=conn,
            )
            if changed:
                _cancel_queued_registration_runs(
                    conn, (job_id,), completed_at=completed_at,
                    error_message=str(changes.get("error_message") or "用户手动取消"),
                )
    else:
        changed = record_store.claim_row(
            record_store.JOBS,
            int(job_id),
            changes=changes,
            guard=f'"status" IN ({placeholders})',
            guard_params=allowed,
        )
    if changed:
        _sync_operation_job(job_id)
    return changed


def claim_job_for_execution(
    job_id: int, *, started_at: str | None = None,
    execution_id: str | None = None, conn=None,
) -> bool:
    """原子领取排队任务；准入调用在同一事务中写入执行身份。"""
    if conn is not None:
        changes = {"status": "running", "started_at": started_at or _registration_now()}
        if execution_id is not None:
            changes["execution_id"] = str(execution_id)
        # 准入锁内不能再开连接同步投影；获准 worker 启动后统一刷新读模型。
        return record_store.claim_row(
            record_store.JOBS, int(job_id), changes=changes,
            guard='"status" = %s', guard_params=("pending",), conn=conn,
        )
    return transition_job_status(
        job_id,
        ("pending",),
        "running",
        started_at=started_at or _registration_now(),
        **({"execution_id": str(execution_id)} if execution_id is not None else {}),
    )


def cancel_pending_jobs(*, batch_id: str | None = None) -> int:
    """一次性取消排队任务；可限定到某个批次。"""
    where = '"status" = %s'
    params: list[Any] = ["pending"]
    if batch_id:
        where += ' AND "batch_id" = %s'
        params.append(str(batch_id))
    completed_at = _registration_now()
    error_message = "用户手动取消"
    with record_store.transaction() as conn:
        cancelled_rows = record_store.patch_rows_where_returning(
            record_store.JOBS,
            changes={
                "status": "cancelled",
                "completed_at": completed_at,
                "error_message": error_message,
            },
            where=where,
            params=params,
            conn=conn,
        )
        _cancel_queued_registration_runs(
            conn, (row["id"] for row in cancelled_rows),
            completed_at=completed_at, error_message=error_message,
        )
    for row in cancelled_rows:
        _sync_operation_job(int(row["id"]))
    return len(cancelled_rows)


def update_job_progress(
    job_id: int,
    stage: str,
    state: str = "running",
    detail: str | None = None,
    *,
    route_attempt_no: int | None = None,
    step_instance_id: str | None = None,
    operation_run_id: int | None = None,
) -> None:
    """记录明确的阶段转换；后续步骤开始不能代替前置步骤的成功证据。"""
    stage = str(stage or "").strip()
    state = str(state or "running").strip().lower()
    if not stage or len(stage) > 80 or not all(char.isalnum() or char in "_-" for char in stage):
        raise ValueError(f"无效任务阶段: {stage}")
    if state not in _JOB_PROGRESS_STATES:
        raise ValueError(f"未知阶段状态: {state}")

    log_file = None
    log_event = None
    set_stage = False
    wait_started = time.perf_counter()
    with job_lock(int(job_id)):
        lock_acquired = time.perf_counter()
        row = record_store.get_row(record_store.JOBS, int(job_id))
        if row is None:
            return
        log_file = row.get("log_file")
        now = _registration_now()
        steps = row.get("progress_steps")
        if not isinstance(steps, dict):
            steps = {}

        current_route_no = max(1, int(row.get("route_attempt_no") or 1))
        event_route_no = max(1, int(route_attempt_no or current_route_no))
        # 回调若明确携带旧线路上下文，只记录事实，不得把旧阶段写回
        # 当前 progress_steps。这样晚到回调不会覆盖当前线路卡片。
        if route_attempt_no is not None and event_route_no != current_route_no:
            transition_id = uuid.uuid4().hex
            log_event = {
                "level": "ERROR" if state == "failed" else "INFO",
                "message": detail or f"任务阶段：{stage} · {state}",
                "task_id": int(job_id),
                "stage": stage,
                "event_type": f"stage.{state}",
                "event_uuid": transition_id,
                "source_system": "registration_progress_events",
                "fields": {
                    "step_state": state, "route_attempt_no": event_route_no,
                    "step_instance_id": str(step_instance_id or transition_id),
                    "operation_run_id": operation_run_id,
                },
                "created_at": now,
            }
        else:
            route_attempt_no = event_route_no
            item = steps.get(stage)
            if not isinstance(item, dict):
                item = {}
            transitions = list(item.get("transitions") or [])
            if not transitions and item.get("transition_id"):
                transitions.append({key: value for key, value in item.items() if key not in {"occurrences", "transitions"}})
            terminal_states = {"success", "failed", "skipped", "stopped"}
            # 同一显式实例已经结束时，迟到的 running 只是审计事实，不能重新打开
            # 当前卡片。新的显式实例仍会正常走下面的 running 分支。
            late_terminal_running = (
                state == "running"
                and step_instance_id is not None
                and str(item.get("step_instance_id") or "") == str(step_instance_id)
                and int(item.get("route_attempt_no") or route_attempt_no) == route_attempt_no
                and item.get("state") in terminal_states
            )
            if late_terminal_running:
                transition_id = uuid.uuid4().hex
                audit_transition = {
                    "state": state,
                    "started_at": now,
                    "occurred_at": now,
                    "route_attempt_no": route_attempt_no,
                    "step_instance_id": str(step_instance_id),
                    "transition_id": transition_id,
                    "evidence": "explicit",
                }
                if detail is not None:
                    audit_transition["detail"] = str(detail)[:300]
                transitions.append(audit_transition)
                item["transitions"] = transitions
                steps[stage] = item
                _patch_job(job_id, {
                    "progress_steps": steps,
                    "progress_updated_at": now,
                    "progress_contract_version": 2,
                })
                log_event = {
                    "level": "INFO",
                    "message": detail or f"任务阶段：{stage} · {state}",
                    "task_id": int(job_id),
                    "stage": stage,
                    "event_type": f"stage.{state}",
                    "event_uuid": transition_id,
                    "source_system": "registration_progress_events",
                    "fields": {
                        "step_state": state,
                        "route_attempt_no": route_attempt_no,
                        "step_instance_id": str(step_instance_id),
                        "operation_run_id": operation_run_id,
                    },
                    "created_at": now,
                }
            else:
                if state == "running" and (
                    item.get("state") != "running"
                    or int(item.get("route_attempt_no") or route_attempt_no) != route_attempt_no
                ):
                    occurrences = item.get("occurrences")
                    if not isinstance(occurrences, list):
                        occurrences = []
                    if item.get("started_at"):
                        occurrences.append({
                            key: item.get(key)
                            for key in ("state", "started_at", "completed_at", "detail", "route_attempt_no")
                            if item.get(key) is not None
                        })
                    item = {
                        "state": "running",
                        "started_at": now,
                        "route_attempt_no": route_attempt_no,
                    }
                    if occurrences:
                        item["occurrences"] = occurrences[-20:]
                elif state in {"success", "failed", "skipped", "stopped"}:
                    item["started_at"] = item.get("started_at") or now
                    item["completed_at"] = now
                    item["route_attempt_no"] = route_attempt_no
                item["state"] = state
                # 阶段开始时间保持不变，每条进度消息另存实际发生时间。
                item["occurred_at"] = now
                item["transition_id"] = uuid.uuid4().hex
                item["step_instance_id"] = str(step_instance_id or item["transition_id"])
                item["evidence"] = "explicit"
                if detail is not None:
                    item["detail"] = str(detail)[:300]
                transitions.append({key: value for key, value in item.items() if key not in {"occurrences", "transitions"}})
                item["transitions"] = transitions
                steps[stage] = item
                changes = {
                    "progress_steps": steps,
                    "progress_stage": stage,
                    "progress_updated_at": now,
                    "progress_contract_version": 2,
                }
                if not row.get("route_attempt_no"):
                    changes["route_attempt_no"] = route_attempt_no
                _patch_job(job_id, changes)
                set_stage = True
                log_event = {
                    "level": "ERROR" if state == "failed" else "INFO",
                    "message": detail or f"任务阶段：{stage} · {state}",
                    "task_id": int(job_id),
                    "stage": stage,
                    "event_type": f"stage.{state}",
                    "event_uuid": item["transition_id"],
                    "source_system": "registration_progress_events",
                    "fields": {
                        "step_state": state,
                        "route_attempt_no": route_attempt_no,
                        "step_instance_id": item["step_instance_id"],
                        "operation_run_id": operation_run_id,
                    },
                    "created_at": now,
                }
    lock_released = time.perf_counter()

    if set_stage:
        task_run_log.set_current_stage(stage, task_id=int(job_id))
    if log_event is not None:
        task_run_log.append(log_file, **log_event)
    finished = time.perf_counter()
    wait_s = lock_acquired - wait_started
    hold_s = lock_released - lock_acquired
    log_s = finished - lock_released
    total_s = finished - wait_started
    if total_s >= 0.5 or wait_s >= 0.5:
        logger.warning(
            "[JobProgress] slow job=%s stage=%s state=%s wait=%.3fs hold=%.3fs log=%.3fs total=%.3fs",
            job_id, stage, state, wait_s, hold_s, log_s, total_s,
        )


def begin_job_route_attempt(
    job_id: int,
    *,
    retry_kind: str,
    retry_reason: str | None = None,
) -> int:
    """Start another automatic route attempt without joining stage durations.

    A registration job can rebuild its browser/proxy and execute the same stages
    again.  Preserve the previous route as an immutable summary and clear the
    current-stage projection so the next route receives fresh timestamps.
    """
    with job_lock(int(job_id)):
        row = record_store.get_row(record_store.JOBS, int(job_id))
        if row is None:
            raise LookupError("任务不存在")
        now = _registration_now()
        current_no = max(1, int(row.get("route_attempt_no") or 1))
        steps = row.get("progress_steps")
        if not isinstance(steps, dict):
            steps = {}
        history = row.get("route_attempts")
        if not isinstance(history, list):
            history = []
        started_values = [
            str(item.get("started_at"))
            for item in steps.values()
            if isinstance(item, dict) and item.get("started_at")
        ]
        fallback_started = row.get("started_at")
        if isinstance(fallback_started, datetime):
            fallback_started = fallback_started.isoformat()
        history.append({
            "route_attempt_no": current_no,
            "status": "retried",
            "started_at": min(started_values) if started_values else fallback_started,
            "completed_at": now,
            "retry_kind": str(retry_kind or "automatic_retry")[:80],
            "retry_reason": str(retry_reason or "")[:300] or None,
            "progress_steps": steps,
        })
        next_no = current_no + 1
        _patch_job(job_id, {
            "route_attempt_no": next_no,
            "internal_retry_count": max(0, int(row.get("internal_retry_count") or 0)) + 1,
            "internal_retry_kind": str(retry_kind or "automatic_retry")[:80],
            "internal_retry_last_reason": str(retry_reason or "")[:300] or None,
            "route_attempts": history[-10:],
            "progress_steps": {},
            "progress_stage": None,
            "progress_updated_at": now,
        })
        return next_no


def record_job_otp_evidence(
    job_id: int,
    *,
    request_kind: str | None = None,
    ui_ack: str | None = None,
    detail: str | None = None,
    failure_code: str | None = None,
) -> None:
    """Append redacted OTP request/delivery evidence to one execution row."""
    with job_lock(int(job_id)):
        row = record_store.get_row(record_store.JOBS, int(job_id))
        if row is None:
            return
        events = row.get("otp_evidence")
        if not isinstance(events, list):
            events = []
        event = {
            "recorded_at": _registration_now(),
            "request_kind": str(request_kind or "")[:40] or None,
            "ui_ack": str(ui_ack or "")[:40] or None,
            "detail": str(detail or "")[:240] or None,
        }
        events.append({key: value for key, value in event.items() if value is not None})
        changes = {
            "otp_evidence": events[-20:],
            "otp_request_count": sum(1 for item in events if item.get("request_kind") in {"initial", "resend", "resume_login"}),
        }
        if failure_code:
            changes["otp_failure_code"] = str(failure_code)[:80]
        _patch_job(job_id, changes)


def finish_job_progress(
    job_id: int,
    *,
    success: bool,
    detail: str | None = None,
    failure_state: str = "failed",
) -> None:
    """收口任务进度：保留具体失败节点，并用“完成”节点展示任务总耗时。"""
    with job_lock(int(job_id)):
        row = record_store.get_row(record_store.JOBS, int(job_id))
        if row is None:
            return
        now = _registration_now()
        steps = row.get("progress_steps")
        if not isinstance(steps, dict):
            steps = {}
        current = str(row.get("progress_stage") or "email")
        if current not in _JOB_PROGRESS_KEYS and current not in steps:
            current = "email"

        overall_started_at = row.get("started_at") or row.get("created_at") or now
        work_stage_keys = tuple(key for key in dict.fromkeys((*_JOB_PROGRESS_KEYS, *steps)) if key != "complete")

        if success:
            for key in work_stage_keys:
                item = steps.get(key)
                if not isinstance(item, dict) or (item.get("state") in {None, "pending"} and not item.get("started_at")):
                    # 没有任何流程上报的节点就是没有执行，不能因为任务整体
                    # 成功/部分成功就在 UI 上伪装成“成功 0 秒”。
                    item = {
                        **(item if isinstance(item, dict) else {}),
                        "state": "skipped",
                        "detail": "该步骤未执行",
                        "evidence": "not_executed",
                        "transition_id": uuid.uuid4().hex,
                        "occurred_at": now,
                    }
                    steps[key] = item
                    continue
                # 已由具体流程上报的终态不能被任务级 success 覆盖；例如账号
                # 注册成功但 Codex 授权失败时，仍应保留失败节点供 UI 提示。
                if item.get("state") not in {"skipped", "success", "failed", "stopped"}:
                    item["state"] = "pending"
                    item["evidence"] = "unconfirmed"
                    item["detail"] = "任务已结束，缺少该步骤的完成记录"
                    item["transition_id"] = uuid.uuid4().hex
                    item["occurred_at"] = now
                    item["event_time_known"] = True
                steps[key] = item
        else:
            terminal_state = "stopped" if failure_state == "stopped" else "failed"
            # 套餐查询可能在 Codex 失败后继续成功。此时当前节点已经是 plan_check，
            # 不能把它误改成失败；优先保留流程中真正失败/停止的节点。
            failed_key = next((
                key for key in work_stage_keys
                if isinstance(steps.get(key), dict)
                and steps[key].get("state") in {"failed", "stopped"}
            ), None)
            target_key = failed_key or (current if current != "complete" else "email")
            item = steps.get(target_key)
            if not isinstance(item, dict):
                item = {"started_at": now}
            if item.get("state") not in {"failed", "stopped", "success", "skipped"}:
                item["state"] = terminal_state
                item["evidence"] = "last_activity"
                item["transition_id"] = uuid.uuid4().hex
                item["occurred_at"] = now
                item["completed_at"] = now
            if detail is not None and not item.get("detail"):
                item["detail"] = str(detail)[:300]
            steps[target_key] = item

            # 失败节点之后、又没有流程上报的步骤均未执行。显式补成 skipped，
            # 避免终态任务仍显示一串“待执行”的编号节点。
            target_index = work_stage_keys.index(target_key)
            for key in work_stage_keys[target_index + 1:]:
                later = steps.get(key)
                if isinstance(later, dict) and later.get("state") not in {None, "pending"}:
                    continue
                steps[key] = {
                    **(later if isinstance(later, dict) else {}),
                    "state": "skipped",
                    "detail": "前置步骤未完成，未执行",
                    "evidence": "not_executed",
                    "transition_id": uuid.uuid4().hex,
                    "occurred_at": now,
                }

        complete_state = "success" if success else ("stopped" if failure_state == "stopped" else "failed")
        complete_item = steps.get("complete")
        if not isinstance(complete_item, dict):
            complete_item = {}
        complete_item.update({
            "state": complete_state,
            "transition_id": uuid.uuid4().hex,
            "occurred_at": now,
            "evidence": "run_status",
            "started_at": overall_started_at,
            "completed_at": now,
            "detail": (
                "任务已完成"
                if success
                else str(detail or ("任务已停止" if complete_state == "stopped" else "任务失败"))[:300]
            ),
        })
        steps["complete"] = complete_item
        _patch_job(job_id, {
            "progress_stage": "complete",
            "progress_steps": steps,
            "progress_updated_at": now,
            "progress_contract_version": 2,
            **({"failure_stage": target_key} if not success else {}),
        })


def recover_interrupted_registration_jobs(
    *,
    excluded_account_ids: Iterable[int] | None = None,
    excluded_source_ids: Iterable[str | int] | None = None,
) -> int:
    """启动时把上个进程遗留的排队/运行任务收口为可重试中断状态。"""
    record_store.init()
    detail = "WebUI 进程重启导致任务中断；浏览器和接码资源将在启动恢复阶段回收，请重新执行任务"
    now = _registration_now()
    recovered_rows: list[dict] = []
    account_changed = False
    active_states = ("pending", "running", "stopping")
    placeholders = ", ".join("%s" for _ in active_states)
    excluded_accounts = sorted({int(item) for item in (excluded_account_ids or ())})
    excluded_sources = sorted({str(item).strip() for item in (excluded_source_ids or ()) if str(item).strip()})
    from core.operations.concurrency import active_execution_keys, admission_transaction
    where_parts = [f'"status" IN ({placeholders})']
    where_params: list[Any] = list(active_states)
    if excluded_accounts:
        where_parts.append('("account_id" IS NULL OR "account_id" <> ALL(%s))')
        where_params.append(excluded_accounts)
    # 恢复与新准入使用同一短事务锁，防止排除快照之后刚获准的任务被收口。
    with admission_transaction() as conn:
        active_keys = active_execution_keys(prefix="registration_job:", conn=conn)
        excluded_sources = sorted(set(excluded_sources) | {
            key.removeprefix("registration_job:") for key in active_keys
        })
        if excluded_sources:
            where_parts.append('"id"::text <> ALL(%s)')
            where_params.append(excluded_sources)
        rows = record_store.list_rows(
            record_store.JOBS,
            where=" AND ".join(where_parts),
            params=where_params,
            order_by="id",
            conn=conn,
        )
        for row in rows:
            current = str(row.get("progress_stage") or "email")
            if current not in _JOB_PROGRESS_KEYS and current not in (row.get("progress_steps") or {}):
                current = "email"
            steps = row.get("progress_steps")
            if not isinstance(steps, dict):
                steps = {}
            item = steps.get(current)
            if not isinstance(item, dict):
                item = {"started_at": row.get("started_at") or now}
            item.update({
                "state": "failed", "detail": detail[:300], "completed_at": now,
                "transition_id": uuid.uuid4().hex, "evidence": "recovery",
                "occurred_at": now,
            })
            steps[current] = item
            changes: dict[str, Any] = {
                # A process restart is not a business failure. Keep it as a
                # distinct terminal state so batch metrics and retry UX do not
                # blame the registration flow.
                "status": "interrupted",
                "error_message": detail,
                "completed_at": now,
                "progress_steps": steps,
                "progress_stage": current,
                "progress_updated_at": now,
                "progress_contract_version": 2,
                "failure_stage": current,
            }
            if row.get("proxy_status") in {"acquiring", "leased"}:
                changes["proxy_status"] = "interrupted"
            if not record_store.claim_row(
                record_store.JOBS,
                int(row["id"]),
                changes=changes,
                guard=f'"status" IN ({placeholders})',
                guard_params=active_states,
                conn=conn,
            ):
                # 另一个进程已经收口/领取了这行；不能把它的更新覆盖回旧状态。
                continue
            recovered_row = dict(row)
            recovered_row.update(changes)
            recovered_rows.append(recovered_row)

            if str(row.get("job_type") or "") == "codex_retry":
                email = str(row.get("email") or "").strip()
                account = record_store.get_row_by(
                    record_store.ACCOUNTS, "email", email, lower=True, conn=conn,
                ) if email else None
                if account is not None and str(account.get("codex_status") or "") == "retrying":
                    account_changed = record_store.claim_row(
                        record_store.ACCOUNTS,
                        int(account["id"]),
                        changes={
                            "codex_status": "failed",
                            "codex_error": "WebUI 进程重启导致 Codex OAuth 中断，请重新补跑",
                            "updated_at": now,
                        },
                        guard='"codex_status" = %s',
                        guard_params=("retrying",),
                        conn=conn,
                    ) or account_changed

    recovered = len(recovered_rows)
    for row in recovered_rows:
        _sync_operation_job(int(row["id"]))
        stage = str(row.get("progress_stage") or "interrupted")
        item = (row.get("progress_steps") or {}).get(stage) or {}
        task_run_log.append(
            row.get("log_file"), level="WARNING", message=detail,
            task_id=int(row["id"]), stage=stage, event_type="run.interrupted",
            event_uuid=item.get("transition_id"), source_system="registration_progress_events",
            fields={"evidence": "recovery", "step_state": "failed"}, created_at=now,
        )
    try:
        from core.storage import registration

        registration.recover_interrupted_runs(
            excluded_account_ids=excluded_accounts,
            excluded_source_ids=excluded_sources,
        )
    except Exception:
        logger.exception("恢复 RegistrationRun 失败")
    return recovered


def list_jobs(limit: int = 100) -> list[dict]:
    return record_store.list_rows(record_store.JOBS, order_by="id DESC", limit=max(1, int(limit)))


def get_job(job_id: int) -> dict | None:
    return record_store.get_row(record_store.JOBS, int(job_id))


def get_latest_registration_job_for_account(account_id: int) -> dict | None:
    """Find the newest registration execution that can be resumed for an account."""
    rows = record_store.list_rows(
        record_store.JOBS,
        where='"account_id" = %s AND "job_type" IN (%s, %s)',
        params=(int(account_id), "registration", "registration_resume"),
        order_by='"id" DESC',
        limit=1,
    )
    return rows[0] if rows else None


def count_registration_jobs_by_batch_email(batch_id: str, email: str) -> int:
    """统计一个批次里已经写入某邮箱的注册任务数。

    这一步用于兼容批次邮箱去重表上线前已经存在的任务：即使旧任务没有对应的
    claim 行，也不能再把同一个邮箱发给当前批次的新任务。
    """
    batch = str(batch_id or "").strip()
    address = str(email or "").strip().lower()
    if not batch or not address:
        return 0
    return record_store.count_rows(
        record_store.JOBS,
        where='"batch_id" = %s AND lower("email") = %s',
        params=(batch, address),
    )


def claim_registration_batch_email(
    batch_id: str,
    email: str,
    *,
    job_id: int | None = None,
    email_source: str | None = None,
) -> bool:
    """原子登记批次邮箱，返回该邮箱是否首次出现在此批次。

    领取失败后邮箱池仍可回收，但 claim 记录故意保留到批次结束，避免后续排队任务
    再拿到同一地址。claim_key 使用规范化邮箱，大小写差异也视为重复。
    """
    batch = str(batch_id or "").strip()
    address = str(email or "").strip().lower()
    if not batch or not address:
        return True

    claim_key = f"{batch}\x1f{address}"
    existing = record_store.get_row_by(
        record_store.REGISTRATION_BATCH_EMAIL_CLAIMS,
        "claim_key",
        claim_key,
    )
    if existing is not None:
        # iCloud HME 会在领取池记录的同一事务内先写 claim。随后服务层的
        # 通用登记调用应对同一 job 幂等，但不能让其他 job 复用该地址。
        return (
            job_id is not None
            and existing.get("job_id") is not None
            and int(existing["job_id"]) == int(job_id)
        )

    # 先检查历史 registration_jobs，覆盖该保护上线前已经产生的重复任务。
    if count_registration_jobs_by_batch_email(batch, address) > 0:
        return False

    claimed_at = _now()
    row_id = record_store.insert_row_if_absent(
        record_store.REGISTRATION_BATCH_EMAIL_CLAIMS,
        "claim_key",
        {
            "claim_key": claim_key,
            "batch_id": batch,
            "email": address,
            "job_id": int(job_id) if job_id is not None else None,
            "email_source": str(email_source or "").strip() or None,
            "claimed_at": claimed_at,
        },
    )
    return row_id is not None


def get_successful_retry_for_job(job_id: int) -> dict | None:
    """返回同一任务链中已成功的其他重试任务，用于保留原任务历史状态并阻止重复重试。

    条件下推到 SQL：get_retry_info 会对列表里每一条任务调用本函数，全表扫描
    在这里会退化成 N+1。root_job_id 上有索引。
    """
    source = record_store.get_row(record_store.JOBS, int(job_id))
    if source is None:
        return None
    root_id = int(source.get("root_job_id") or source.get("id") or 0)
    matches = record_store.list_rows(
        record_store.JOBS,
        where='"root_job_id" = %s AND "status" = %s AND id <> %s',
        params=(root_id, "success", int(job_id)),
        order_by="id DESC",
        limit=1,
    )
    return matches[0] if matches else None


def list_retry_root_jobs(job_ids: list[int]) -> dict[int, dict]:
    """按 ID 窄投影读取重试资格/归属身份核验所需字段，避免解压 registration_jobs.data。"""
    ids = sorted({int(value) for value in (job_ids or []) if value is not None})
    if not ids:
        return {}
    if not readonly_task_query():
        record_store.init()
    from psycopg.rows import dict_row

    table = postgres_store.qualified(record_store.JOBS.name)
    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT id, root_job_id, parent_job_id, attempt_id, account_id, email, "
            f"batch_id, status, job_type, job_email_source AS email_source "
            f"FROM {table} WHERE id = ANY(%s)",
            (ids,),
        )
        return {int(row["id"]): dict(row) for row in cur.fetchall()}


def get_successful_retries_for_jobs(jobs: list[dict]) -> dict[int, dict]:
    """一次查询返回每条任务同链上的成功重试，供管理列表批量投影。"""
    rows = [row for row in (jobs or []) if row.get("id") is not None]
    if not rows:
        return {}
    if not readonly_task_query():
        record_store.init()
    from psycopg.rows import dict_row

    roots = sorted({int(row.get("root_job_id") or row.get("id") or 0) for row in rows})
    table = postgres_store.qualified(record_store.JOBS.name)
    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(
            f'SELECT id, root_job_id, status, account_id, email, batch_id '
            f'FROM {table} WHERE "root_job_id" = ANY(%s) AND "status" = %s ORDER BY id DESC',
            (roots, "success"),
        )
        successes = [dict(row) for row in cur.fetchall()]
    by_root: dict[int, list[dict]] = {}
    for success in successes:
        root_id = int(success.get("root_job_id") or success.get("id") or 0)
        by_root.setdefault(root_id, []).append(success)
    out: dict[int, dict] = {}
    for row in rows:
        job_id = int(row["id"])
        root_id = int(row.get("root_job_id") or job_id)
        match = next((item for item in by_root.get(root_id, []) if int(item.get("id") or 0) != job_id), None)
        if match is not None:
            out[job_id] = match
    return out


def _fetch_retry_account_candidates(
    account_ids: list[int],
    emails: list[str],
) -> list[dict]:
    """按 ID 与邮箱窄投影读取重试判定所需字段，避免对 TOAST data 重复解压解析。"""
    table = postgres_store.qualified(record_store.ACCOUNTS.name)
    cols = """
        a.id, a.email,
        NULLIF(BTRIM(COALESCE(d.account_status, '')), '') AS account_status,
        a.codex_status, a.codex_credential_state, a.plan_check_status, a.deactivated,
        CASE WHEN a.account_has_access_token THEN 'present' ELSE '' END AS access_token,
        CASE WHEN NULLIF(BTRIM(COALESCE(d.totp_secret, '')), '') IS NOT NULL
             THEN 'present' ELSE '' END AS totp_secret,
        NULLIF(BTRIM(COALESCE(d.registration_checkpoint, '')), '') AS registration_checkpoint,
        NULLIF(BTRIM(COALESCE(d.registration_target_status, '')), '') AS registration_target_status,
        NULLIF(BTRIM(COALESCE(d.target_status, '')), '') AS target_status,
        CASE WHEN NULLIF(BTRIM(COALESCE(d.password, '')), '') IS NOT NULL
             THEN 'present' ELSE '' END AS password,
        CASE WHEN NULLIF(BTRIM(COALESCE(d.login_password, '')), '') IS NOT NULL
             THEN 'present' ELSE '' END AS login_password,
        CASE WHEN NULLIF(BTRIM(COALESCE(d.registration_password, '')), '') IS NOT NULL
             THEN 'present' ELSE '' END AS registration_password,
        CASE WHEN NULLIF(BTRIM(COALESCE(d.account_password, '')), '') IS NOT NULL
             THEN 'present' ELSE '' END AS account_password,
        jsonb_build_object(
            'registration_checkpoint', ej.registration_checkpoint,
            'account_password_state', ej.account_password_state,
            'totp_setup_pending', ej.totp_setup_pending,
            'twofa', CASE WHEN jsonb_typeof(ej.twofa) = 'object'
                          THEN jsonb_build_object('status', ej.twofa->'status')
                          ELSE NULL END,
            'account_password', CASE WHEN NULLIF(BTRIM(COALESCE(ej.account_password, '')), '') IS NOT NULL
                                     THEN 'present' ELSE '' END,
            'registration_password', CASE WHEN NULLIF(BTRIM(COALESCE(ej.registration_password, '')), '') IS NOT NULL
                                          THEN 'present' ELSE '' END,
            'login_password', CASE WHEN NULLIF(BTRIM(COALESCE(ej.login_password, '')), '') IS NOT NULL
                                   THEN 'present' ELSE '' END
        ) AS extra_json
    """
    lateral_from = f"""
        FROM {table} a
        CROSS JOIN LATERAL jsonb_to_record(COALESCE(a.data, '{{}}'::jsonb)) AS d(
            account_status text,
            totp_secret text,
            registration_checkpoint text,
            registration_target_status text,
            target_status text,
            password text,
            login_password text,
            registration_password text,
            account_password text,
            extra_json jsonb
        )
        CROSS JOIN LATERAL jsonb_to_record(
            CASE
                WHEN jsonb_typeof(d.extra_json) = 'object' THEN d.extra_json
                WHEN jsonb_typeof(d.extra_json) = 'string'
                     AND (d.extra_json #>> '{{}}') IS JSON OBJECT
                    THEN (d.extra_json #>> '{{}}')::jsonb
                ELSE '{{}}'::jsonb
            END
        ) AS ej(
            registration_checkpoint jsonb,
            account_password_state jsonb,
            totp_setup_pending jsonb,
            twofa jsonb,
            account_password text,
            registration_password text,
            login_password text
        )
    """
    from psycopg.rows import dict_row

    rows: list[dict] = []
    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        if account_ids:
            cur.execute(
                f"SELECT {cols} {lateral_from} WHERE a.id = ANY(%s) ORDER BY a.id DESC",
                (account_ids,),
            )
            rows.extend(dict(row) for row in cur.fetchall())
        found_emails = {str(row.get("email") or "").strip().lower() for row in rows}
        missing_emails = sorted(set(emails) - found_emails)
        if missing_emails:
            cur.execute(
                f"SELECT {cols} {lateral_from} WHERE lower(a.email) = ANY(%s) ORDER BY a.id DESC",
                (missing_emails,),
            )
            rows.extend(dict(row) for row in cur.fetchall())
    return rows


def get_accounts_for_jobs(
    jobs: list[dict], *, attempts_by_root: Mapping[int, dict] | None = None,
    projection: str | None = None,
) -> dict[int, dict]:
    """先核验显式注册归属，再批量关联账号；查询次数不随任务数增长。"""
    rows = [row for row in (jobs or []) if row.get("id") is not None]
    if not rows:
        return {}
    from core.storage.registration.account_links import registration_account_link

    linked = [row for row in rows if row.get("attempt_id") is not None]
    roots = {int(row["id"]): row for row in rows}
    preloaded_roots = _RETRY_ROOT_JOBS.get()
    if preloaded_roots:
        for root_id, root in preloaded_roots.items():
            if root is not None:
                roots.setdefault(int(root_id), root)
    if linked:
        from core.storage import registration

        root_ids = sorted({int(row.get("root_job_id") or row["id"]) for row in linked})
        if attempts_by_root is None:
            attempts_by_root = registration.get_attempts_for_root_jobs(root_ids)
        missing_roots = [value for value in root_ids if value not in roots]
        if missing_roots:
            roots.update(list_retry_root_jobs(missing_roots))
    identities = {}
    for row in rows:
        if row.get("attempt_id") is not None:
            root_id = int(row.get("root_job_id") or row["id"])
            identity = registration_account_link(row, roots.get(root_id), attempts_by_root.get(root_id))
            if identity is None or identity[1] is None:
                continue
        else:
            identity = (str(row.get("email") or "").strip().casefold(), row.get("account_id"))
        identities[int(row["id"])] = identity
    account_ids = sorted({int(value[1]) for value in identities.values() if value[1] is not None})
    emails = sorted({value[0] for value in identities.values() if value[0] and value[1] is None})
    fallback_batches = sorted({str(row.get("batch_id")) for row in rows
                               if str(row.get("batch_id") or "").strip() and int(row["id"]) in identities
                               and identities[int(row["id"])][1] is None})
    duplicate_emails = set()
    if fallback_batches and emails:
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"SELECT batch_id, lower(btrim(email)) FROM {postgres_store.qualified(record_store.JOBS.name)} "
                "WHERE batch_id = ANY(%s) AND lower(btrim(email)) = ANY(%s) "
                "GROUP BY batch_id, lower(btrim(email)) HAVING COUNT(*) > 1",
                (fallback_batches, emails),
            )
            duplicate_emails = {(row[0], row[1]) for row in cur.fetchall()}
    accounts: list[dict] = []
    # 列表重试投影只需要身份/凭据状态，不需要套餐响应原文；这些 JSONB
    # 字段单条约 5–15 KB，50 条任务就会多读几百 KB。
    data_exclude = (
        "plan_check_result_json",
        "plan_last_success_result_json",
        "plan_check_country_results",
        "account_promotions",
        "promotion_query_snapshot",
        "quota_windows",
    )
    effective_projection = projection or ("retry" if _RETRY_ACCOUNT_PROJECTION.get() else "full")
    if account_ids or emails:
        if effective_projection == "retry":
            decorated = _fetch_retry_account_candidates(account_ids, emails)
        else:
            candidates = []
            if account_ids:
                candidates.extend(record_store.list_rows(
                    record_store.ACCOUNTS,
                    where="id = ANY(%s)",
                    params=(account_ids,),
                    order_by="id DESC",
                    data_exclude=data_exclude,
                    exclude_columns=("chatgpt_session",),
                ))
            found_emails = {str(account.get("email") or "").strip().lower() for account in candidates}
            missing_emails = sorted(set(emails) - found_emails)
            if missing_emails:
                candidates.extend(record_store.list_rows(
                    record_store.ACCOUNTS,
                    where="lower(email) = ANY(%s)",
                    params=(missing_emails,),
                    order_by="id DESC",
                    data_exclude=data_exclude,
                    exclude_columns=("chatgpt_session",),
                ))
            explicit_ids = set(account_ids)
            accounts = [account for account in candidates if int(account["id"]) in explicit_ids]
            found_explicit_emails = {str(account.get("email") or "").strip().lower() for account in accounts}
            missing_explicit_emails = set(emails) - found_explicit_emails
            accounts.extend(account for account in candidates
                            if str(account.get("email") or "").lower() in missing_explicit_emails)
            decorated = [_decorate_account(account) for account in accounts]
    else:
        decorated = []
    by_id = {int(account["id"]): account for account in decorated}
    by_email = {str(account.get("email") or "").strip().lower(): account for account in decorated}
    out: dict[int, dict] = {}
    for row in rows:
        identity = identities.get(int(row["id"]))
        if identity is None:
            continue
        email, account_id = identity
        if account_id is not None:
            account = by_id.get(int(account_id))
        elif (str(row.get("batch_id") or ""), email) not in duplicate_emails:
            account = by_email.get(email)
        else:
            account = None
        if account is not None and (not email or str(account.get("email") or "").strip().casefold() == email):
            out[int(row["id"])] = account
    return out


def delete_job(job_id: int, *, delete_log: bool = True, allow_running: bool = False) -> bool:
    """
    删除一个注册任务记录；默认同时删除该任务日志文件。返回是否删除到记录。
    默认不删除 running 任务，避免后台线程仍在执行但前端记录消失。
    """
    deleted, _skipped = delete_jobs(
        [job_id], delete_log=delete_log, allow_running=allow_running
    )
    return bool(deleted)


def delete_jobs(job_ids: list[int], *, delete_log: bool = True, allow_running: bool = False) -> tuple[list[dict], list[dict]]:
    """一条 SQL 批量删除任务；状态判断与删除原子完成。"""
    ids = {int(value) for value in (job_ids or [])}
    if not ids:
        return [], []
    where = "id = ANY(%s)"
    params: list[Any] = [sorted(ids)]
    if not allow_running:
        where += " AND COALESCE(status, '') NOT IN ('running', 'stopping')"
    rows = record_store.delete_rows_where_returning(
        record_store.JOBS,
        where=where,
        params=params,
    )
    seen = {int(row["id"]) for row in rows}
    missing = ids - seen
    current = {
        int(row["id"]): row
        for row in record_store.list_rows(
            record_store.JOBS,
            where="id = ANY(%s)",
            params=(sorted(missing),),
            order_by="id",
        )
    } if missing else {}
    skipped = [
        {
            "id": job_id,
            "reason": "运行中，不能删除" if current.get(job_id, {}).get("status") in {"running", "stopping"} else "任务不存在",
        }
        for job_id in sorted(missing)
    ]
    if rows:
        try:
            from core import operation_task_store

            operation_task_store.mark_registration_jobs_deleted(int(row["id"]) for row in rows)
        except Exception:
            logger.exception("标记统一任务来源已删除失败：job_ids=%s", sorted(seen))
    if delete_log:
        for row in rows:
            log_file = row.get("log_file")
            if not log_file:
                continue
            try:
                task_run_log.resolve_path(str(log_file)).unlink(missing_ok=True)
            except Exception:
                pass
    return rows, skipped
