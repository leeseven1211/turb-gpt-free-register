"""受理账号补全的独立刷新、配置和 Codex 子任务。"""
from __future__ import annotations

from core.accounts.completion_handoff import register_child_dependency, save_handoff


def submit_refresh_child(state, remaining):
    entry = state.entry
    context = state.context
    account_id = state.account_id
    email = state.email
    task_id = state.task_id
    task_trigger = state.task_trigger
    result_summary = state.result_summary
    task_store = state.task_store
    settings = state.settings
    planned_steps = state.planned_steps
    account = entry.db.get_account(int(account_id)) or {}
    # 按本次任务冻结的配置执行，历史注册检查点不取消补全计划。
    current_plan = state.completion_plan(account, settings)
    if "refresh_at" not in current_plan["missing_steps"]:
        stale_message = "补全时刷新 AT 已关闭，旧补全计划已失效，请重新点击补全账号"
        result_summary["stale_plan"] = True
        state.finish(
            task_id,
            status="cancelled",
            message=stale_message,
            result_summary=result_summary,
            validation_method="account_completion_plan",
        )
        return
    queued = entry.live_check_service.enqueue_account_live_check(
        account_id=int(account_id),
        email=str(account.get("email") or email),
        trigger=f"{task_trigger}_refresh_at",
        proxy=None,
        force_refresh=True,
        allow_missing_token=True,
        **state.child_config("refresh_at"),
    )
    if queued.get("busy") and not (queued.get("source_id") or queued.get("task_id")):
        # 占用尚未对应到持久子任务时退队等待，避免生成无法续接的父任务。
        raise entry.task_gateway.OperationLeaseUnavailable(
            queued.get("error") or "刷新 AT 暂时被占用，等待下一轮派发"
        )
    result_summary["refresh_at"] = {
        "accepted": bool(queued.get("accepted")),
        "busy": bool(queued.get("busy")),
        "task_id": queued.get("task_id"),
        "message": queued.get("error") or "刷新 AT 已入队",
    }
    task_store.append_event(
        task_id,
        stage="refresh_token",
        message="补全计划中的刷新 AT 已作为独立操作入队",
        detail={"accepted": bool(queued.get("accepted")), "busy": bool(queued.get("busy"))},
        state="success" if queued.get("accepted") or queued.get("busy") else "failed",
    )
    remaining.discard("refresh_at")
    if not queued.get("accepted") and not queued.get("busy"):
        state.boundary_code = queued.get("reason_code") or queued.get("error_code") or "completion_child_submission_rejected"
        raise RuntimeError(queued.get("error") or "刷新 AT 入队失败")
    if remaining:
        result_summary["deferred_steps"] = [step for step in planned_steps if step in remaining]
        task_store.append_event(
            task_id,
            stage="plan",
            message="等待刷新 AT 完成后再执行其余补全步骤，请在刷新完成后重新点击补全账号",
            detail={"deferred_steps": result_summary["deferred_steps"]},
            state="skipped",
        )
    result_summary["awaiting_steps"] = ["refresh_at"]
    result_summary["continuation_steps"] = [
        step for step in planned_steps if step in remaining
    ]
    dependency_payload = {
        "account_id": int(account_id),
        "email": str(account.get("email") or email),
        "task_trigger": task_trigger,
        "remaining_steps": [step for step in planned_steps if step in remaining],
        "settings": dict(settings or {}),
        "result_summary": result_summary,
    }
    save_handoff(
        state, child_source_system=str(queued.get("source_system") or "account_action_tasks"),
        child_source_id=queued.get("task_id") or queued.get("source_id"), payload=dependency_payload,
    )
    state.release_parent_reservation()
    state.finish(
        task_id,
        status="partial_success",
        message="刷新 AT 已提交，成功后系统将自动继续补全步骤",
        result_summary=result_summary,
        validation_method="account_completion_plan",
    )
    # 父任务的部分成功结果先落库，随后已结束的子任务才能触发续接。
    register_child_dependency(
        state,
        child_source_system=str(queued.get("source_system") or "account_action_tasks"),
        child_source_id=queued.get("task_id") or queued.get("source_id"),
        payload=dependency_payload,
    )
    return context.last_result if context is not None else None


def submit_setup_child(state, remaining, setup_steps):
    entry = state.entry
    context = state.context
    account_id = state.account_id
    email = state.email
    task_id = state.task_id
    task_trigger = state.task_trigger
    result_summary = state.result_summary
    task_store = state.task_store
    settings = state.settings
    planned_steps = state.planned_steps
    queued_setup = entry.setup_execution.submit_native_account_setup_child(
        context,
        steps=set(setup_steps),
        task_trigger=task_trigger,
    )
    result_summary["account_setup"] = {
        "accepted": bool(queued_setup.get("accepted")),
        "busy": bool(queued_setup.get("busy")),
        "task_id": queued_setup.get("task_id"),
        "run_id": queued_setup.get("run_id"),
        "message": queued_setup.get("error") or "账号配置已入队",
    }
    if not queued_setup.get("accepted") and not queued_setup.get("busy"):
        state.boundary_code = queued_setup.get("reason_code") or queued_setup.get("error_code") or "completion_child_submission_rejected"
        raise RuntimeError(queued_setup.get("error") or "账号配置入队失败")
    child_source_id = str(queued_setup.get("source_id") or "")
    setup_child_matches = child_source_id == str(
        queued_setup.get("_setup_child_source_id") or ""
    )
    if queued_setup.get("busy") and not child_source_id:
        # 解析不到持久占用任务时退回重试，避免写入无法续接的部分成功状态。
        raise entry.task_gateway.OperationLeaseUnavailable(
            "账号配置 child 暂时被占用，等待下一轮 durable dispatcher"
        )
    if setup_child_matches:
        remaining -= setup_steps
    result_summary["awaiting_steps"] = ["account_setup"]
    result_summary["continuation_steps"] = [
        step for step in planned_steps if step in remaining
    ]
    task_store.append_event(
        task_id,
        stage="account_setup",
        message=(
            "账号密码/2FA 已作为独立 durable child 入队，成功后自动继续"
        ),
        detail={
            "accepted": bool(queued_setup.get("accepted")),
            "busy": bool(queued_setup.get("busy")),
            "task_id": queued_setup.get("task_id"),
            "blocked_by_existing": not setup_child_matches,
        },
        state="success" if queued_setup.get("accepted") or queued_setup.get("busy") else "failed",
    )
    dependency_payload = {
        "account_id": int(account_id),
        "email": email,
        "task_trigger": task_trigger,
        "remaining_steps": [step for step in planned_steps if step in remaining],
        "settings": dict(settings or {}),
        "result_summary": result_summary,
    }
    save_handoff(
        state, child_source_system=str(queued_setup.get("source_system") or entry.RUNTIME_SOURCE_SYSTEM),
        child_source_id=queued_setup.get("task_id") or child_source_id, payload=dependency_payload,
    )
    state.release_parent_reservation()
    state.finish(
        task_id,
        status="partial_success",
        message="账号配置已提交，成功后系统将自动继续补全步骤",
        result_summary=result_summary,
        validation_method="account_completion_plan",
    )
    register_child_dependency(
        state,
        child_source_system=str(queued_setup.get("source_system") or entry.RUNTIME_SOURCE_SYSTEM),
        child_source_id=queued_setup.get("task_id") or child_source_id,
        payload=dependency_payload,
    )
    return context.last_result


def submit_codex_child(state, remaining):
    entry = state.entry
    account_id = state.account_id
    email = state.email
    task_id = state.task_id
    task_trigger = state.task_trigger
    result_summary = state.result_summary
    task_store = state.task_store
    settings = state.settings
    planned_steps = state.planned_steps
    task_store.append_event(
        task_id,
        stage="codex",
        message="开始提交 Codex OAuth 独立操作",
        state="running",
    )
    queued = entry.codex_operation_service.submit(
        email,
        trigger=f"{task_trigger}_codex",
        driver=str(settings.get("codex_driver") or "same_as_registration"),
        completion_auth=True,
        **state.child_config("codex"),
    )
    result_summary["codex"] = {
        "accepted": bool(queued.get("accepted")),
        "busy": bool(queued.get("busy")),
        "task_id": queued.get("task_id"),
        "run_id": queued.get("run_id"),
        "message": queued.get("error") or "Codex OAuth 已入队",
    }
    task_store.append_event(
        task_id,
        stage="codex",
        message="Codex OAuth 已作为独立操作入队" if queued.get("accepted") or queued.get("busy") else "Codex OAuth 入队失败",
        detail={"accepted": bool(queued.get("accepted")), "busy": bool(queued.get("busy"))},
        state="success" if queued.get("accepted") or queued.get("busy") else "failed",
    )
    if not queued.get("accepted") and not queued.get("busy"):
        state.boundary_code = queued.get("reason_code") or queued.get("error_code") or "completion_child_submission_rejected"
        raise RuntimeError(queued.get("error") or "Codex OAuth 入队失败")
    remaining.discard("codex")
    result_summary["awaiting_steps"] = ["codex"]
    result_summary["continuation_steps"] = [
        step for step in planned_steps if step in remaining
    ]
    codex_child_task_id = queued.get("task_id")
    codex_dependency_payload = {
        "account_id": int(account_id),
        "email": email,
        "task_trigger": task_trigger,
        "remaining_steps": [step for step in planned_steps if step in remaining],
        "settings": dict(settings or {}),
        "result_summary": result_summary,
    }
    save_handoff(
        state, child_source_system=str(queued.get("source_system") or "native_operations"),
        child_source_id=queued.get("task_id") or queued.get("source_id"), payload=codex_dependency_payload,
    )
    state.release_parent_reservation()
    return queued, codex_child_task_id, codex_dependency_payload
