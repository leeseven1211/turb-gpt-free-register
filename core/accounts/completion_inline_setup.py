"""兼容入口的内联账号配置和诊断。"""
from __future__ import annotations


def execute_inline_setup(state, remaining, setup_steps):
    """兼容任务内联配置，返回父任务是否已写入终态。"""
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
        stage="account_setup",
        message=f"开始执行账号配置步骤：{'、'.join(state.step_labels[step] for step in planned_steps if step in setup_steps)}",
        detail={"steps": sorted(setup_steps)},
        state="running",
    )
    try:
        setup_result = entry.codex_retry_service.run_twofa_worker(
            email,
            clear_log=False,
            task_id=task_id,
            task_trigger=task_trigger,
            steps=setup_steps,
            manage_task=False,
            twofa_driver_override=str(settings.get("twofa_driver") or "auto"),
            password_driver_override=str(settings.get("password_driver") or "roxy"),
            plan_driver_override=str(settings.get("plan_check_driver") or "protocol"),
        )
    except (
        entry.task_gateway.OperationSettlementPending,
        entry.task_gateway.OperationSettlementConflict,
        entry.task_gateway.OperationSettlementFenced,
    ):
        raise
    except Exception as exc:
        state.setup_observation["diagnostic"] = entry.setup_diagnostics.step_diagnostic(
            "account_setup", {"error_code": "account_action_request_unknown"}, exc=exc,
        )
        raise

    def legacy_marking_checkpoint():
        from core.operations.runtime import OperationCancelled, check_cancelled

        check_cancelled()
        try:
            entry.codex_retry_service.check_stop_requested(email)
        except entry.codex_retry_service.CodexRetryStopped as exc:
            # 旧停止信号继续走补全原收口，不能被标记 helper 归为存储故障。
            raise OperationCancelled(str(exc)) from exc

    entry.mark_invalid_email_result(
        int(account_id), email, setup_result, checkpoint=legacy_marking_checkpoint,
    )
    if "email_invalid_marking" in setup_result:
        result_summary["email_invalid_marking"] = setup_result["email_invalid_marking"]
    diagnostic = entry.setup_diagnostics.merge_step_diagnostics(setup_result)
    if diagnostic is not None:
        state.setup_observation["diagnostic"] = diagnostic
    result_summary["account_setup"] = {
        "ok": bool(setup_result.get("ok")),
        "status": setup_result.get("status"),
        "message": setup_result.get("message"),
        "plan_check": setup_result.get("plan_check"),
        "password_setup": setup_result.get("password_setup"),
        "password_driver": setup_result.get("password_driver"),
        "twofa_setup": setup_result.get("twofa_setup"),
        "step_results": setup_result.get("step_results"),
        "setup_step_results": setup_result.get("setup_step_results"),
        "twofa_driver": setup_result.get("twofa_driver"),
        "auth_source": setup_result.get("auth_source"),
        "browser_opened": setup_result.get("browser_opened"),
        "account_status_persisted": setup_result.get("account_status_persisted"),
    }
    setup_status = str(setup_result.get("status") or "").lower()
    if setup_status == "deactivated":
        state.refresh_completion_state()
        state.finish(
            task_id,
            status="deactivated",
            message="账号已废号，已停止补全",
            error=str(setup_result.get("message") or "account_deactivated"),
            result_summary=result_summary,
            validation_method="account_completion_plan",
            **state.setup_observation,
        )
        return True
    if setup_status == "unsupported":
        state.refresh_completion_state()
        state.finish(
            task_id,
            status="unsupported",
            message="账号配置包含当前不支持的步骤",
            error=str(setup_result.get("message") or "账号配置步骤当前不支持"),
            result_summary=result_summary,
            validation_method="account_completion_plan",
            **state.setup_observation,
        )
        return True
    if not setup_result.get("ok"):
        raise RuntimeError(setup_result.get("message") or "账号配置步骤未完成")
    task_store.append_event(
        task_id,
        stage="account_setup",
        message="账号配置实际执行已确认完成",
        detail={"steps": sorted(setup_steps)},
        state="success",
    )
    plan_outcome = setup_result.get("plan_check") or {}
    remaining -= setup_steps
    if "plan_check" in setup_steps and not bool(plan_outcome.get("ok")):
        # 套餐查询依赖独立的 AT/接口状态；它失败时不应把已经完成
        # 的密码或 2FA 重新标成整任务失败。保留待处理步骤，供后续
        # 单独重试套餐查询。
        result_summary["pending_steps"] = ["plan_check"]
        result_summary["plan_check_error"] = plan_outcome.get("message") or "套餐补全未完成"
        task_store.append_event(
            task_id,
            stage="plan_check",
            message="密码/2FA 已完成，套餐查询待后续单独重试",
            level="WARNING",
            detail={"error": result_summary["plan_check_error"]},
            state="skipped",
        )
    return False
