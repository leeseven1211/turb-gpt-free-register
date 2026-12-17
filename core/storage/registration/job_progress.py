"""注册任务的步骤证据和进度事件。"""
from __future__ import annotations

import logging
import time
import uuid

from core.operations import run_log as task_run_log
from core.storage.registration.job_legacy_callbacks import _registration_now
from core.storage.registration.job_source_writes import mutate_job, transition_payload

logger = logging.getLogger("core.storage.registration.jobs_repository")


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
_TERMINAL_JOB_STATUSES = frozenset({
    "success", "failed", "partial_success", "stopped", "cancelled",
    "interrupted", "request_unknown", "manual_reconcile",
})


def update_job_progress(
    job_id: int,
    stage: str,
    state: str = "running",
    detail: str | None = None,
    *,
    route_attempt_no: int | None = None,
    step_instance_id: str | None = None,
    operation_run_id: int | None = None,
    sync_projection: bool = True,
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
    with mutate_job(job_id, sync_projection=sync_projection) as mutation:
        lock_acquired = time.perf_counter()
        row = mutation.row
        if row is None:
            return
        log_file = row.get("log_file")
        now = _registration_now()
        steps = row.get("progress_steps")
        if not isinstance(steps, dict):
            steps = {}

        current_route_no = max(1, int(row.get("route_attempt_no") or 1))
        event_route_no = max(1, int(route_attempt_no or current_route_no))
        job_closed = (
            str(row.get("status") or "").strip().lower() in _TERMINAL_JOB_STATUSES
            or row.get("completed_at") is not None
            or (
                isinstance(steps.get("complete"), dict)
                and steps["complete"].get("evidence") == "run_status"
            )
        )
        # 回调若明确携带旧线路上下文或任务已经终态收口，只记录事实，不得把旧阶段写回
        # 当前 progress_steps / progress_stage，避免晚到回调覆盖当前线路卡片或终态阶段。
        if (route_attempt_no is not None and event_route_no != current_route_no) or job_closed:
            transition_id = uuid.uuid4().hex
            fields = {
                "step_state": state,
                "route_attempt_no": event_route_no,
                "step_instance_id": str(step_instance_id or transition_id),
                "operation_run_id": operation_run_id,
            }
            if job_closed:
                fields["late_after_close"] = True
            log_event = {
                "level": "ERROR" if state == "failed" else "INFO",
                "message": detail or f"任务阶段：{stage} · {state}",
                "task_id": int(job_id),
                "stage": stage,
                "event_type": f"stage.{state}",
                "event_uuid": transition_id,
                "source_system": "registration_progress_events",
                "fields": fields,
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
                mutation.changes = {
                    "progress_steps": steps,
                    "progress_updated_at": now,
                    "progress_contract_version": 2,
                }
                mutation.payload = transition_payload(stage, audit_transition)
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
                mutation.changes = changes
                mutation.payload = transition_payload(stage, transitions[-1])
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
