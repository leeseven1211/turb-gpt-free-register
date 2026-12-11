"""依据冻结设置和账号状态投影注册后处理的重跑动作。"""

from core.registration.postprocess import summarize_postprocess


def project_followup_retry(
    job: dict, account: dict | None, info: dict, *, codex_status: str,
) -> dict:
    """由现有账号和历史进度投影原注册及后处理的重跑动作。"""
    from core.registration import service

    steps = job.get("progress_steps") if isinstance(job.get("progress_steps"), dict) else {}
    codex_step = steps.get("codex") if isinstance(steps.get("codex"), dict) else {}
    codex_step_state = str(codex_step.get("state") or "").strip().lower()
    # 注册任务明确记录为 skipped 时，以任务运行事实为准。历史上曾在注册已
    # 跳过 Codex 后误创建补跑任务，随后把账号的兼容字段写成 failed；不能让
    # 这个旧字段再次把“跳过”展示成 Codex 失败。
    if codex_step_state == "skipped" and codex_status != "deactivated":
        codex_status = "skipped"
    twofa_step = steps.get("twofa") if isinstance(steps.get("twofa"), dict) else {}
    current_twofa_ready = service._account_twofa_ready(account)
    # 旧注册 Job 的失败步骤只保留为历史证据；当前账号已有完整 2FA 事实时，
    # 不能再让旧失败标记把当前任务显示成 partial_success。
    twofa_failed = str(twofa_step.get("state") or "") == "failed" and not current_twofa_ready
    if not twofa_failed and account:
        extra = service._account_extra(account)
        twofa = extra.get("twofa") if isinstance(extra, dict) else None
        twofa_failed = (
            isinstance(twofa, dict)
            and str(twofa.get("status") or "") == "failed"
            and not current_twofa_ready
        )

    registration_snapshot = job.get("config_snapshot") if isinstance(job.get("config_snapshot"), dict) else None
    password_required = bool(registration_snapshot.get("password_enabled", True)) if registration_snapshot else True
    plan_check_required = bool(registration_snapshot.get("plan_check_enabled", True)) if registration_snapshot else True
    twofa_required = (
        bool(registration_snapshot.get("twofa_enabled", True))
        if registration_snapshot
        else str(twofa_step.get("state") or "").strip().lower() != "skipped"
    )
    codex_required = bool(registration_snapshot.get("codex_enabled", True)) if registration_snapshot else codex_status != "skipped"
    from core.accounts.password_evidence import password_is_confirmed

    setup_missing = bool(account) and (
        (password_required and not password_is_confirmed(account))
        or (plan_check_required and not service._account_plan_ready(account))
        or (twofa_required and not service._account_twofa_ready(account, twofa_failed))
    )

    if account and job.get("account_id") is not None:
        codex_complete = (not codex_required) or codex_status in {"success", "skipped"}
        info["display_status"] = (
            "success"
            if codex_complete and not setup_missing
            else "partial_success"
        )

    # Expose the durable action vocabulary alongside the legacy single-action
    # projection.  A single account can legitimately need more than one
    # independent follow-up (for example Codex plus plan check).
    if account:
        twofa_state = "failed" if twofa_failed else "success" if service._account_twofa_ready(account) else "pending"
        codex_state = codex_status or "failed"
        plan_state = "success" if service._account_plan_ready(account) else "pending"
        summary = summarize_postprocess(
            core_success=True,
            password_present=password_is_confirmed(account),
            password_required=password_required,
            outcomes={
                "twofa": {"status": twofa_state, "ok": twofa_state == "success"},
                "codex": {"status": codex_state, "ok": codex_state in {"success", "skipped"}},
                "plan_check": {"status": plan_state, "ok": plan_state == "success"},
            },
            twofa_required=twofa_required,
            codex_enabled=codex_required,
            plan_check_required=plan_check_required,
        )
        info["next_actions"] = [action.as_dict() for action in summary.next_actions]

    if account:
        if codex_status == "deactivated":
            info["next_actions"] = []
            info["retry_reason"] = "账号已废号，不能补跑 Codex"
            return info
        if (
            setup_missing
            and codex_status in {"success", "skipped"}
            and password_is_confirmed(account)
            and service._account_twofa_ready(account, twofa_failed)
            and not service._account_plan_ready(account)
        ):
            info.update({
                "retryable": True,
                "retry_action": "plan_check",
                "retry_label": "重试套餐查询",
                "retry_reason": "账号核心、密码和 2FA 已就绪，仅套餐状态待确认",
            })
            return info
        if codex_status in {"success", "skipped"}:
            if setup_missing:
                config_only = not twofa_failed and (
                    not password_is_confirmed(account)
                    or not service._account_plan_ready(account)
                )
                info.update({
                    "retryable": True,
                    "retry_action": "twofa",
                    "retry_label": "补齐账号配置" if config_only else "重试 2FA",
                    "retry_reason": (
                        "账号和 Codex 已完成，重新登录补齐账号密码、套餐和 Authenticator 2FA"
                        if codex_status == "success"
                        else "账号已创建，Codex 当前为跳过状态，重新登录补齐账号配置"
                    ),
                })
                return info
            info["retry_reason"] = (
                "账号和 Codex 授权均已完成"
                if codex_status == "success"
                else "账号已完成，Codex 自动授权已跳过"
            )
            return info
        if codex_status == "attention_required":
            info["next_actions"] = []
            info["retry_reason"] = "Codex 登录验证结果待核对，不能自动重新提交"
            return info
        info.update({
            "retryable": True,
            "retry_action": "codex",
            "retry_label": "补跑 Codex",
        })
        return info

    info.update({
        "retryable": True,
        "retry_action": "registration",
        "retry_label": "重试",
        "next_actions": [{
            "action": "registration_new",
            "reason": "未发现已持久化账号，可按 Attempt 恢复策略重新开始",
            "retryable": True,
        }],
    })
    return info
