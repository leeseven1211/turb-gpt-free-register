"""注册提交证据、结果分类与 Run 收口。"""

import logging

from core.operations.errors import REGISTRATION_REQUEST_UNKNOWN_CAUSE_CODES

logger = logging.getLogger("core.registration_service")


def _registration_request_unknown_facts(result: dict | None) -> dict[str, object]:
    """只保存固定原因码、明确响应布尔值及安全的失败诊断。"""
    from core.operations.errors import safe_registration_diagnostics
    from core.registration.route_recovery import safe_registration_recovery_audit

    facts: dict[str, object] = {"outcome": "request_unknown"}
    if not isinstance(result, dict):
        return facts
    cause_code = result.get("cause_code")
    if isinstance(cause_code, str) and cause_code in REGISTRATION_REQUEST_UNKNOWN_CAUSE_CODES:
        facts["cause_code"] = cause_code
    if type(result.get("register_response_confirmed")) is bool:
        facts["register_response_confirmed"] = result["register_response_confirmed"]
    diagnostics = safe_registration_diagnostics(result.get("registration_diagnostics"))
    if diagnostics:
        facts["registration_diagnostics"] = diagnostics
    if result.get("route_recovery_blocked") is True:
        facts["route_recovery_blocked"] = True
    audit = safe_registration_recovery_audit(result.get("registration_recovery_audit"))
    if audit:
        facts["registration_recovery_audit"] = audit
    return facts


def _mark_registration_request_unknown(message: str, *, facts: dict[str, object] | None = None) -> None:
    """Persist an ambiguous password submit without allowing a fresh registration."""
    from core.registration import service

    attempt_id = getattr(service._THREAD_CTX, "attempt_id", None)
    if attempt_id is None:
        return
    try:
        from core.storage import registration

        safe_facts = _registration_request_unknown_facts(facts)
        registration.mark_request_unknown(
            int(attempt_id),
            target="identity",
            identity_response_confirmed=safe_facts.get("register_response_confirmed") is True,
            run_id=getattr(service._THREAD_CTX, "run_id", None),
            job_id=getattr(service._THREAD_CTX, "job_id", None),
            execution_id=getattr(service._THREAD_CTX, "execution_id", None),
            message=str(message or "密码提交结果待确认")[:1000],
            detail={"next_action": "reconcile_session", **safe_facts},
        )
    except Exception:
        logger.exception("[Job %s] 写入密码提交 request_unknown 失败", getattr(service._THREAD_CTX, "job_id", None))


def _mark_registration_manual_reconcile(message: str, *, detail: dict | None = None) -> None:
    """Persist a remote-existing/ambiguous registration for operator reconciliation."""
    from core.registration import service

    attempt_id = getattr(service._THREAD_CTX, "attempt_id", None)
    if attempt_id is None:
        return
    try:
        from core.storage import registration

        registration.mark_manual_reconcile(
            int(attempt_id),
            run_id=getattr(service._THREAD_CTX, "run_id", None),
            job_id=getattr(service._THREAD_CTX, "job_id", None),
            execution_id=getattr(service._THREAD_CTX, "execution_id", None),
            message=str(message or "远端账号需要人工对账")[:1000],
            detail=detail or {"next_action": "account_reconcile"},
        )
    except Exception:
        logger.exception("[Job %s] 写入 manual_reconcile 失败", getattr(service._THREAD_CTX, "job_id", None))


def registration_result_status(result: dict | None) -> str:
    """注册未确认完成一律按失败收口，远端未知事实另存于 Attempt。"""
    if not isinstance(result, dict):
        return "failed"
    if "core_persisted" in result:
        # 待验证账号也有 account_id，浏览器拿到的 Token 仍可能只在内存中。
        # 新驱动必须明确确认核心落库，不能用这两个字段推断持久化成功。
        return "success" if (
            result.get("core_persisted") is True
            and result.get("account_id")
            and not result.get("registration_pending")
        ) else "failed"
    # 兼容尚未提供明确落库事实的外部驱动与历史结果。
    if not result.get("registration_pending") and result.get("account_id") and str(result.get("access_token") or "").strip():
        return "success"
    if result.get("manual_reconcile") or result.get("request_unknown") or result.get("registration_pending"):
        return "failed"
    return "success" if result.get("success") or result.get("registration_success") else "failed"


def _persisted_result_error(result: dict | None, message: object) -> str:
    """Keep a driver's stable error code visible to the task projection.

    Legacy jobs persist one error string while the driver returns structured
    fields.  Prefixing the safe code lets the unified operation projection
    classify the task consistently without storing page bodies or credentials.
    """
    text = str(message or "").strip()
    code = str((result or {}).get("error_code") or "").strip() if isinstance(result, dict) else ""
    if not code and isinstance(result, dict) and result.get("request_unknown"):
        code = "request_unknown"
    if code and code.casefold() not in text.casefold():
        text = f"{code}: {text}" if text else code
    return text[:500]


def _confirmed_postprocess_email_unusable(result: dict | None) -> dict | None:
    """只接受 OAuth 明确返回的永久失效标志，不能从普通失败文案推断。"""
    if not isinstance(result, dict):
        return None
    candidates = (result, result.get("codex"))
    for candidate in candidates:
        if isinstance(candidate, dict) and candidate.get("email_permanently_unusable") is True:
            return candidate
    return None


def _finish_registration_run(
    status: str, *, error_message: str | None = None, result_summary: dict | None = None,
    diagnostic_result=None, diagnostic_driver: str | None = None,
    diagnostic_error: Exception | None = None, route_attempt_no: int | None = None,
) -> None:
    from core.registration import service

    run_id = getattr(service._THREAD_CTX, "run_id", None)
    if run_id is None:
        return
    from core.registration.failure_diagnostics import collect_terminal_diagnostic

    summary = result_summary or {}
    observation, marker = collect_terminal_diagnostic(
        diagnostic_result if diagnostic_result is not None else summary,
        status=status, driver=diagnostic_driver, error=diagnostic_error, route_attempt_no=route_attempt_no,
    )
    if marker is not None:
        summary = {**summary, "registration_diagnostic_source": marker}
    try:
        from core.storage import registration

        finished = registration.finish_run(
            int(run_id),
            status=str(status or "failed"),
            error_code="request_unknown" if status == "request_unknown" else None,
            error_message=error_message,
            result_summary=summary,
        )
    except Exception:
        logger.exception("[Job %s] 收口 RegistrationRun 失败: run_id=%s", getattr(service._THREAD_CTX, "job_id", None), run_id)
        return
    # 旧 job 先终态化，RegistrationRun 后收口；再同步一次才能把安全原因
    # 带到统一任务中心的当前任务与历史 Run。
    job_id = getattr(service._THREAD_CTX, "job_id", None)
    if job_id is not None:
        try:
            from core import operation_task_store

            operation_task_store.sync_registration_job(int(job_id))
        except Exception:
            logger.exception("[Job %s] 同步 RegistrationRun 原因到任务中心失败", job_id)
        if observation is not None and isinstance(finished, dict):
            expected_source = {key: finished.get(key) for key in (
                "id", "job_id", "attempt_id", "execution_id", "status", "result_summary",
            )}
            try:
                operation_task_store.refresh_registration_diagnostic(
                    int(job_id), diagnostic=observation,
                    expected_registration_run={**expected_source, "source": marker},
                )
            except Exception as error:
                logger.warning("[Job %s] 写入注册终态规范诊断失败：%s", job_id, type(error).__name__)


def _mark_registration_result(result: dict | None) -> None:
    """Advance Attempt after a driver result without changing legacy status rules."""
    from core.registration import service

    attempt_id = getattr(service._THREAD_CTX, "attempt_id", None)
    if attempt_id is None or not isinstance(result, dict):
        return
    checkpoint = "completed" if result.get("postprocess_success") and not result.get("next_actions") else "postprocessing"
    try:
        from core.storage import registration

        registration.advance_checkpoint(
            int(attempt_id),
            checkpoint,
            run_id=getattr(service._THREAD_CTX, "run_id", None),
            job_id=getattr(service._THREAD_CTX, "job_id", None),
            execution_id=getattr(service._THREAD_CTX, "execution_id", None),
            message="注册核心与后处理结果已记录" if checkpoint == "completed" else "注册核心成功，仍有后处理动作",
            detail={
                "next_actions": result.get("next_actions") or [],
                "account_readiness": result.get("account_readiness"),
            },
            target_status="completed" if checkpoint == "completed" else "account_available",
        )
    except Exception:
        logger.exception("[Job %s] 写入注册结果 checkpoint 失败", getattr(service._THREAD_CTX, "job_id", None))
