"""查活与刷新 AT 的任务阶段报告及凭据事件投影。"""
from __future__ import annotations

from collections.abc import Callable

from core.operations import run_log as task_run_log
from core.operations.reporter import TaskReporter


class _ReporterAdapter:
    """Keep the old worker vocabulary while routing native events to ``ctx``."""

    def __init__(
        self,
        task_id: int | None,
        context=None,
        *,
        finish_operation: bool = True,
        parent_step_id: str | None = None,
    ):
        self._legacy = self._new_legacy_reporter(task_id) if context is None else None
        self._context = context
        self._finish_operation = bool(finish_operation)
        self._parent_step_id = str(parent_step_id or "").strip() or None

    def _new_legacy_reporter(self, task_id: int | None) -> TaskReporter:
        return TaskReporter(task_id)

    def _set_current_stage(self, stage: str, **details) -> None:
        task_run_log.set_current_stage(stage, **details)

    def start(self, message: str = "开始执行") -> None:
        if self._context is None:
            self._legacy.start(message)
        else:
            self._native_report("preflight", state="running", message=message)

    def _native_report(self, stage: str, **event):
        if self._parent_step_id:
            from core.operations.stages import normalize_stage

            detail = dict(event.get("detail") or {})
            detail.setdefault("main_step_id", self._parent_step_id)
            normalized_child = normalize_stage(stage)
            if normalized_child and normalized_child != self._parent_step_id:
                detail.setdefault("child_step_id", normalized_child)
            detail.setdefault("raw_stage", stage)
            event = {**event, "detail": detail}
        self._set_current_stage(
            stage, task_id=getattr(self._context, "task_id", None),
            run_id=getattr(self._context, "run_id", None),
            identifier_namespace="operation",
        )
        result = self._context.report(stage=stage, **event)
        if isinstance(result, dict):
            self._set_current_stage(
                stage,
                event_id=result.get("event_id", result.get("id")),
                event_uuid=result.get("event_uuid"),
                source_event_id=result.get("source_event_id"),
                source_system=result.get("source_system"),
                main_step_id=result.get("main_step_id"),
            )
        return result

    def stage(self, stage: str, state: str, message: str, **kwargs) -> None:
        if self._context is None:
            self._legacy.stage(stage, state, message, **kwargs)
        else:
            self._native_report(stage, state=state, message=message, **kwargs)

    def note(self, message: str, *, stage: str = "event", **kwargs) -> None:
        if self._context is None:
            self._legacy.note(message, stage=stage, **kwargs)
        else:
            self._native_report(stage, message=message, **kwargs)

    def resource(self, event_type: str, message: str, *, stage: str = "network", **kwargs) -> None:
        if self._context is None:
            self._legacy.resource(event_type, message, stage=stage, **kwargs)
        else:
            self._native_report(stage, message=message, event_type=event_type, **kwargs)

    def finish(self, *, status: str, message: str, **kwargs) -> None:
        if self._context is None:
            self._legacy.finish(status=status, message=message, **kwargs)
            return
        summary = dict(kwargs.get("result_summary") or {})
        for key in ("route", "validation_method"):
            if kwargs.get(key) is not None:
                summary[key] = kwargs[key]
        if not self._finish_operation:
            self._native_report(
                stage="nested_live_check",
                message=message,
                detail={**summary, "status": status},
            )
            return
        self._context.finish(
            status=status,
            message=message,
            error=kwargs.get("error"),
            result_summary=summary,
            diagnostic=kwargs.get("diagnostic"),
        )


def _report_roxy_password_evidence(reporter: TaskReporter, result: dict) -> None:
    """密码、邮箱挑战和会话分别呈现，不用最终失败覆盖已确认密码。"""
    facts = result.get("auth_facts")
    if not isinstance(facts, dict):
        return
    status = facts.get("credential_check")
    labels = {
        "verified": ("success", "账号密码验证通过"),
        "accepted": ("success", "账号密码设置已被接受"),
        "rejected": ("failed", "远端拒绝本次账号密码提交"),
        "unknown": ("failed", "本次密码提交结果未确认"),
        "skipped": ("skipped", "本次认证未提交账号密码"),
    }
    if status in labels:
        state, message = labels[status]
        reporter.stage("login_password", state, message, detail={"auth_facts": facts})
    email_state = facts.get("email_challenge")
    if email_state in {"success", "failed", "skipped"}:
        reporter.stage("email_otp", email_state, {
            "success": "邮箱验证码已通过", "failed": "邮箱验证码未完成", "skipped": "本次认证未进入邮箱验证码处理",
        }[email_state])
    if not result.get("ok"):
        reporter.stage("token", "failed", "本次未取得并保存有效 AT")


def _report_protocol_v2_refresh(
    reporter: TaskReporter, result: dict, *, diagnostics_for: Callable[[object], dict | None],
) -> None:
    """投影 v2/v3 的真实认证步骤，避免把会话复用显示成密码或验证码成功。"""
    auth_method = str(result.get("auth_method") or "protocol_v2")
    session_reused = bool(result.get("session_reused")) or auth_method == "session_cookie"
    protocol_label = "Protocol v3" if result.get("live_check_driver") == "protocol_v3" else "Protocol v2"
    password_status = str(result.get("password_auth_status") or "")
    diagnostics = diagnostics_for(result.get("auth_diagnostics")) or {}
    operation = diagnostics.get("operation")
    if operation == "password_email_fallback":
        operation = diagnostics.get("cause_operation")
    mfa_failed = not result.get("ok") and operation in {"mfa_issue_challenge", "mfa_verify"}
    if mfa_failed and not password_status and auth_method.startswith("password"):
        password_status = "rejected" if result.get("error") == "password_rejected_email_fallback_failed" else "verified"
    is_roxy_fallback = bool(result.get("fallback_used")) and result.get("validation_method") == "roxy_email_otp"
    uses_email = (
        "email" in auth_method
        or auth_method == "legacy_email_otp"
        or result.get("error") in {
            "password_rejected_email_fallback_failed",
            "passwordless_fallback_unavailable",
            "email_verification_required",
        }
    )
    uses_mfa = "mfa" in auth_method or mfa_failed
    mfa_status = "success" if uses_mfa and result.get("ok") else "skipped" if not uses_mfa else "failed"
    email_status = "success" if uses_email and (result.get("ok") or mfa_failed) else "skipped" if not uses_email else "failed"
    if result.get("live_check_driver") == "protocol_v3" or result.get("challenge_chain"):
        # 已确认挑战的成功回执不能被后续回调或 Session 失败覆盖。
        if result.get("mfa_status") in {"success", "failed", "skipped"}:
            mfa_status = result["mfa_status"]
        if result.get("email_otp_status") in {"success", "failed", "skipped"}:
            email_status = result["email_otp_status"]

    if session_reused:
        reporter.stage("login_password", "skipped", "已复用有效登录会话，本次无需密码认证")
    elif password_status == "rejected":
        reporter.stage(
            "login_password",
            "failed",
            "保存的账号密码被拒绝，保留密码错误证据",
            level="WARNING",
            detail={"auth_method": auth_method},
        )
    elif password_status == "verified":
        reporter.stage("login_password", "success", "账号密码验证通过")
    elif password_status == "skipped":
        reporter.stage("login_password", "skipped", "本次认证未提交账号密码，按服务端挑战继续认证"
                       if result.get("live_check_driver") == "protocol_v3" else "本次认证未提交账号密码，按邮箱验证码认证")
    elif auth_method == "legacy_email_otp":
        reporter.stage("login_password", "skipped", "账号没有保存密码，沿用邮箱认证")
    elif result.get("ok"):
        reporter.stage(
            "authenticate",
            "success",
            "Roxy 浏览器认证已完成" if is_roxy_fallback else "协议认证已完成",
            detail={"auth_method": auth_method},
        )
    else:
        reporter.stage(
            "authenticate",
            "failed",
            "Roxy 浏览器认证未完成" if is_roxy_fallback else f"{protocol_label} 认证未完成",
            level="ERROR",
            detail={
                "error": result.get("error"),
                "auth_method": auth_method,
                "auth_diagnostics": diagnostics_for(result.get("auth_diagnostics")),
            },
        )

    reporter.stage(
        "mfa_challenge",
        mfa_status,
        "TOTP MFA 验证已完成" if mfa_status == "success" else "本次认证未进入 TOTP MFA" if mfa_status == "skipped" else "TOTP MFA 未完成",
        level="ERROR" if mfa_status == "failed" else "INFO",
        detail={"auth_method": auth_method, **({"auth_diagnostics": diagnostics} if mfa_failed else {})},
    )
    reporter.stage(
        "email_otp",
        email_status,
        "邮箱验证码已通过" if email_status == "success" else "本次认证未使用邮箱验证码" if email_status == "skipped" else "邮箱验证码未完成",
        level="ERROR" if email_status == "failed" else "INFO",
        detail={"auth_method": auth_method, "fallback_used": bool(result.get("fallback_used"))},
    )
    if result.get("ok"):
        reporter.stage("authenticate", "success", "账号认证已完成", detail={"auth_method": auth_method, "fallback_used": bool(result.get("fallback_used"))})
        reporter.stage("token", "success", "最新 AT 已获取并保存")
    elif operation in {"oauth_callback", "session_fetch"}:
        reporter.stage(
            "authenticate", "failed" if operation == "oauth_callback" else "success",
            "OAuth 回调未完成" if operation == "oauth_callback" else "账号认证已完成，正在确认 Session",
            level="ERROR" if operation == "oauth_callback" else "INFO",
            detail={"auth_diagnostics": diagnostics},
        )
        if operation == "session_fetch":
            reporter.stage("token", "failed", "认证后的 Session 未取得有效 AT", level="ERROR", detail={"auth_diagnostics": diagnostics})


def _report_refresh_finished(
    reporter, result, selected_refresh_driver, *, report_roxy_password, report_protocol_refresh, cause_code_for,
) -> None:
    """按已确定的刷新结果上报原有阶段和原因。"""
    if result.get("live_check_driver") == "browser_roxy":
        report_roxy_password(reporter, result)
    if selected_refresh_driver == "browser_roxy" or result.get("live_check_driver") == "browser_roxy":
        from core.accounts.liveness.roxy.refresh_errors import ROXY_LOGIN_CAUSES, roxy_login_failure_code

        error_message = str(result.get("error") or "")
        page_error = result.get("error_code") in {
            "password_change_required", "password_page_error", "auth_operation_timeout", "auth_context_missing",
            "roxy_proxy_tunnel_failed",
            "roxy_password_prepare_timeout",
        }
        login_cause = ROXY_LOGIN_CAUSES.get(result.get("error_code") or roxy_login_failure_code(error_message))
        failure_message = error_message if page_error else login_cause[1] if login_cause else "Roxy 浏览器登录未完成"
        failed_stage = {
            "open": "browser", "driver": "browser", "navigation": "page",
        }.get(result.get("failure_stage"))
        stage = failed_stage if not result.get("ok") and failed_stage else "authenticate"
        reporter.stage(
            stage, "success" if result.get("ok") else "failed",
            "Roxy 浏览器登录已完成" if result.get("ok") else failure_message,
            level="INFO" if result.get("ok") else "ERROR",
            detail={"auth_method": result.get("auth_method"), "error": result.get("error"),
                    "error_code": cause_code_for(result),
                    **({"child_step_id": stage} if stage in {"browser", "page"} else {})},
        )
        if result.get("ok"):
            reporter.stage("token", "success", "最新 AT 已获取并保存")
    elif selected_refresh_driver in {"protocol_v2", "protocol_v3"}:
        report_protocol_refresh(reporter, result)
    elif result.get("ok"):
        reporter.stage("authenticate", "success", "邮箱登录已完成")
        reporter.stage("email_otp", "success", "登录验证已通过")
        reporter.stage("token", "success", "最新 AT 已获取并保存")
    else:
        reporter.stage(
            "authenticate", "failed", "邮箱登录刷新 AT 未完成",
            level="ERROR", detail={"error": result.get("error")},
        )
