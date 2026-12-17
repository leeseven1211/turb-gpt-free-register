"""注册结果投影及工作线程退出时的持久化和租约清理。"""

from core.operations.errors import REGISTRATION_REQUEST_UNKNOWN_CAUSE_CODES
from core.registration.job_state import RegistrationJob


def record_result(job: RegistrationJob, result) -> None:
    from core.registration import service
    from core.registration.route_recovery import result_route_failure

    job_id, current = job.job_id, job.current
    log_logger = job.logger
    job.diagnostic_result = result
    if isinstance(result, dict):
        from dataclasses import asdict
        # 所有终态都保存当前诊断；是否未知仍由本次结果单独决定。
        final_facts = service._registration_request_unknown_facts(result)
        final_facts.pop("outcome", None)
        job.unknown_facts.update(final_facts)
        # 原线路失败属于审计事实；关闭失败只撤销恢复许可，不抹掉原原因。
        final_failure = result_route_failure(result)
        if final_failure is not None:
            job.unknown_facts["route_failure"] = asdict(final_failure)
        cause = result.get("cause_code")
        if isinstance(cause, str) and cause in REGISTRATION_REQUEST_UNKNOWN_CAUSE_CODES:
            job.unknown_facts["cause_code"] = cause
    # Codex 失败时注册账号可能已经创建并保存。代理地区属于账号注册事实，
    # 不能只在整项任务 success 时落库，否则后续补跑/查套餐无法稳定沿用地区。
    if isinstance(result, dict) and result.get("account_id") and job.proxy_lease is not None:
        service.db.update_account_registration_proxy(
            int(result.get("account_id")),
            provider=job.proxy_lease.provider,
            region=job.proxy_lease.region,
        )
    result_is_dict = isinstance(result, dict)
    confirmed_unusable = service._confirmed_postprocess_email_unusable(result)
    if service.is_stop_requested(job_id) and confirmed_unusable is None:
        # run_registration 正常返回前，各注册驱动已经完成邮箱状态收口。
        # 这里不能再次释放：失败邮箱可能已经被下一任务重新领取，二次释放
        # 会把别的线程正在使用的租约错误改回 available。
        from core.registration.progress_async import flush_job_progress

        flush_job_progress(job_id, drop_running=True, timeout=3.0)
        service.db.finish_job_progress(
            job_id, success=False, detail="用户手动停止", failure_state="stopped",
            status="stopped", error="用户手动停止",
        )
        log_logger.warning(f"[Job {job_id}] 已按用户请求停止")
        return
    registration_succeeded = bool(
        result_is_dict
        and service.registration_result_status(result) == "success"
    )
    partial_success = bool(
        registration_succeeded
        and (
            result.get("partial_success")
            or result.get("postprocess_success") is False
            or not result.get("success")
        )
    )
    if confirmed_unusable is not None:
        result_email = str(result.get("email") or job.email or "").strip()
        unusable_code = str(confirmed_unusable.get("account_unusable_error_code") or "").strip()
        unusable_message = str(
            confirmed_unusable.get("message") or result.get("error") or "账号已明确永久失效"
        ).strip()
        unusable_reason = (
            f"{unusable_code}: {unusable_message}"
            if unusable_code and unusable_code.casefold() not in unusable_message.casefold()
            else unusable_message
        )
        persisted_err = service._persisted_result_error(result, unusable_reason)
        service._mark_job_email_permanently_unusable(
            result_email,
            unusable_reason,
            source=job.selected_source,
        )
        service._mark_registration_attempt_deactivated(
            result.get("account_id"),
            unusable_message,
            error_code=unusable_code or None,
        )
        from core.registration.progress_async import flush_job_progress

        flush_job_progress(job_id, drop_running=True, timeout=3.0)
        service.db.finish_job_progress(
            job_id, success=False, detail=persisted_err[:300],
            status="failed",
            email=result.get("email"),
            account_id=result.get("account_id"),
            error=persisted_err,
        )
        log_logger.error("[Job %s] Codex 明确确认账号永久失效: %s", job_id, unusable_reason)
    elif registration_succeeded:
        service._mark_registration_result(result)
        warning = service._persisted_result_error(result, result.get("error"))
        registration_pending = bool(
            not result.get("success")
            and result.get("account_id")
            and (
                result.get("registration_pending")
                or not str(result.get("access_token") or "").strip()
            )
        )
        if not registration_pending:
            completed_email = str(result.get("email") or job.email or "").strip()
            completed_account_id = int(result.get("account_id")) if result.get("account_id") else None
            service._mark_completed_registration_email(
                completed_email,
                completed_account_id,
                resumed=str(current.get("job_type") or "") == "registration_resume",
                source=job.selected_source,
            )
        if registration_pending:
            # 密码已经保存只能说明账号进入了“待邮箱验证”，不能把当前
            # 验证码节点及后续未执行节点涂成绿色。先保留真实失败节点，
            # finish_job_progress 再把从未上报的后续节点收口为 skipped。
            from core.registration.progress_async import flush_job_progress

            flush_job_progress(job_id, drop_running=False, timeout=3.0)
            progress = service.db.get_job(job_id) or {}
            failed_stage = str(progress.get("progress_stage") or "email_otp")
            if failed_stage not in {key for key, _label in service.db.JOB_PROGRESS_STAGES} or failed_stage == "complete":
                failed_stage = "email_otp"
            service._persist_job_progress(
                job_id,
                failed_stage,
                state="failed",
                detail=(warning or "账号已保存，邮箱验证尚未完成")[:300],
                sync=True,
            )
        from core.registration.progress_async import flush_job_progress

        flush_job_progress(job_id, drop_running=True, timeout=3.0)
        final_status = "partial_success" if partial_success else "success"
        service.db.finish_job_progress(
            job_id, success=True,
            status=final_status,
            email=result.get("email"),
            account_id=result.get("account_id"),
            # 后续线路成功后清除触发自动重试的临时错误。
            error=warning,
        )
        if partial_success:
            if registration_pending:
                log_logger.warning(
                    "[Job %s] 密码已提交并保存恢复检查点，远端结果待确认: %s",
                    job_id,
                    warning or "请继续登录同一账号完成邮箱验证",
                )
            else:
                log_logger.warning(
                    "[Job %s] 注册主体成功，后置步骤部分未完成: %s",
                    job_id,
                    warning or "请查看 Codex/2FA 子步骤",
                )
        else:
            log_logger.info(f"[Job {job_id}] 成功: {result.get('email')}")
    else:
        # 注意：失败也可能伴随 account_id（如 Codex 失败但账号已注册成功）
        err = (result or {}).get("error") if isinstance(result, dict) else "unknown"
        persisted_err = service._persisted_result_error(result, err)
        result_email = (result or {}).get("email") if isinstance(result, dict) else None
        request_unknown = bool(isinstance(result, dict) and result.get("request_unknown"))
        manual_reconcile = bool(isinstance(result, dict) and result.get("manual_reconcile"))
        pre_account_transport_failure = service._is_pre_account_transport_failure(result)
        email_submission_unconfirmed = bool(result_is_dict and result.get("email_submission_unconfirmed"))
        if request_unknown and not pre_account_transport_failure and not email_submission_unconfirmed:
            job.unknown_facts.update(service._registration_request_unknown_facts(result))
            service._mark_registration_request_unknown(
                str(err or "密码提交结果待确认"), facts=job.unknown_facts,
            )
        if manual_reconcile:
            service._mark_registration_manual_reconcile(
                str(err or "远端账号已存在，需要人工协调"),
                detail={"next_action": "account_reconcile", "remote_identity": "existing"},
            )
        if result_is_dict and result.get("registration_pending"):
            from core.registration.progress_async import flush_job_progress

            flush_job_progress(job_id, drop_running=False, timeout=3.0)
            progress = service.db.get_job(job_id) or {}
            failed_stage = str(progress.get("progress_stage") or "email_otp")
            if failed_stage not in {key for key, _label in service.db.JOB_PROGRESS_STAGES} or failed_stage == "complete":
                failed_stage = "email_otp"
            service._persist_job_progress(
                job_id, failed_stage, state="failed", detail=persisted_err[:300], sync=True,
            )
        try:
            from core.registration.debug import capture_current_failure
            capture_current_failure(str(err)[:1000])
        except Exception:
            service.logger.exception("[Job %s] 保存失败诊断现场失败", job_id)
        from core.registration.progress_async import flush_job_progress

        flush_job_progress(job_id, drop_running=True, timeout=3.0)
        service.db.finish_job_progress(
            job_id, success=False, detail=persisted_err[:300],
            status=service.registration_result_status(result),
            email=result_email,
            account_id=(result or {}).get("account_id") if isinstance(result, dict) else None,
            error=persisted_err,
        )
        email_to_handle = str(result_email or job.email or "").strip()
        service._retain_job_email(
            email_to_handle,
            str(err),
            source=job.selected_source,
        )
        if manual_reconcile or request_unknown:
            log_logger.warning("[Job %s] 注册未确认成功，按失败收口；保留原邮箱和恢复断点供重跑: %s", job_id, err)
        else:
            log_logger.error(f"[Job {job_id}] 失败: {err}")


def finish_job(job: RegistrationJob) -> None:
    from core.registration import service

    job_id, proxy_batch_id = job.job_id, job.proxy_batch_id
    service.mark_execution_state("cleaning")
    final_job = service.db.get_job(job_id) or {}
    final_status = str(final_job.get("status") or "failed").strip().lower()
    if final_status not in {"queued", "running", "success", "partial_success", "failed", "stopped", "cancelled", "interrupted", "request_unknown", "manual_reconcile"}:
        final_status = "failed"
    if final_status in {"queued", "running"}:
        final_status = "failed"
        # 工作线程若在写终态前退出，Run 收口不能只改内存变量：任务行也必须
        # 从 running 落成 interrupted，否则前端会永远显示“运行中”。
        try:
            service.db.transition_job_status(
                job_id, ("queued", "running"), "failed",
                error="worker_interrupted: 工作线程未写入终态，已由收口兜底",
                completed_at=service._now_iso(),
            )
        except Exception:
            service.logger.exception("[Job %s] 兜底工作线程终态失败", job_id)
        final_job = service.db.get_job(job_id) or final_job
    from core.registration.failure_diagnostics import registration_observed_driver

    diagnostic_driver = registration_observed_driver(
        (job.call_options or {}).get("registration_driver"), job.existing_password if job.call_options is not None else None,
    )
    service._finish_registration_run(
        final_status,
        error_message=str(final_job.get("error") or "")[:2000] or None,
        result_summary={
            "job_id": job_id, "status": final_status,
            **job.unknown_facts,
        },
        diagnostic_result=job.diagnostic_result,
        diagnostic_driver=diagnostic_driver,
        diagnostic_error=job.diagnostic_error,
        route_attempt_no=final_job.get("route_attempt_no"),
    )
    if job.proxy_lease is not None:
        try:
            from core.proxy.provider import release_proxy

            if job.proxy_cf_failure:
                release_proxy(job.proxy_lease, reason="auth_cloudflare_challenge", fault=True)
            elif job.proxy_transport_failure:
                release_proxy(job.proxy_lease, reason="transport_failure", fault=True)
            else:
                release_proxy(job.proxy_lease, reason=str(final_job.get("status") or "completed"))
            service.db.update_job(job_id, proxy_status="released")
        except Exception:
            service.logger.exception("[Job %s] 释放代理租约失败", job_id)
    if proxy_batch_id:
        try:
            from core.proxy.provider import finalize_registration_proxy_batch

            finalize_registration_proxy_batch(proxy_batch_id)
        except Exception:
            service.logger.exception("[Job %s] 收口注册代理批次失败", job_id)
    service._deactivate_job(job_id)
