"""注册异常分类、邮箱保留与部分成功收口。"""
from __future__ import annotations

import logging
import re
from dataclasses import asdict

from core.auth.protocol.openai_auth import AccountUnusableError
from core.registration.route_recovery import safe_registration_recovery_audit

logger = logging.getLogger(__name__)


class ProtocolOssRequestUnknown(RuntimeError):
    """上游写请求已发出，但本地尚未确认远端结果。"""

    def __init__(self, message: str, *, register_response_confirmed: bool = False,
                 cause_diagnostics: dict | None = None, registration_diagnostics: dict | None = None):
        super().__init__(message)
        from core.operations.errors import registration_diagnostic_cause_code, safe_registration_diagnostics

        self.register_response_confirmed = register_response_confirmed is True
        self.registration_diagnostics = safe_registration_diagnostics(registration_diagnostics)
        self.cause_diagnostics = {}
        self.cause_code = registration_diagnostic_cause_code(self.registration_diagnostics)
        if isinstance(cause_diagnostics, dict) and cause_diagnostics.get("operation") == "profile_submit":
            from core.network.response_diagnostics import safe_auth_error

            status = cause_diagnostics.get("http_status")
            if type(status) is int and 400 <= status <= 599:
                self.http_status = status
                self.cause_diagnostics = {
                    "operation": "profile_submit", "http_status": status,
                    "auth_error": safe_auth_error(cause_diagnostics.get("auth_error")),
                }
                if status == 409 and self.cause_diagnostics["auth_error"].get("code") == "invalid_state":
                    self.cause_code = "account_create_invalid_state"
                elif status == 400 and self.cause_diagnostics["auth_error"].get("code") == "user_already_exists":
                    self.cause_code = "account_create_user_already_exists"


class ProtocolOssManualReconcile(RuntimeError):
    """恢复到已有账号的额外验证，但本地没有可复用的凭据。"""


def registration_failure(
    exc, *, email, selected_source, account_id, core_persistence_started,
    flow_result, _label, salvaged_core, saved_access_token,
):
    from core.email.provider import mark_email_permanently_unusable, retain_email

    from core.registration.errors import (
        _protocol_registration_cause_code,
        _safe_protocol_registration_error,
    )
    from core.operations.errors import registration_diagnostic_cause_code, safe_registration_diagnostics

    registration_diagnostics = safe_registration_diagnostics(getattr(exc, "registration_diagnostics", None))
    diagnostic_cause = registration_diagnostic_cause_code(registration_diagnostics)
    request_unknown = isinstance(exc, ProtocolOssRequestUnknown)
    manual_reconcile = isinstance(exc, ProtocolOssManualReconcile)
    if request_unknown:
        # A started write or incomplete session is not evidence of a local
        # persistence failure, nor of a confirmed registration response.
        cause_code = exc.cause_code or diagnostic_cause or "user_register_result_unknown"
    elif core_persistence_started and account_id is None:
        cause_code = "registration_checkpoint_failed"
    else:
        cause_code = diagnostic_cause or _protocol_registration_cause_code(
            exc,
            str(exc),
            register_accepted=False,
            checkpoint_account_id=account_id,
            otp_send_in_flight=False,
        )
    password_entry_cause = getattr(exc, "cause_code", "")
    if password_entry_cause in {
        "registration_checkpoint_failed",
        "password_entry_navigation_failed", "password_entry_navigation_timeout", "password_entry_not_offered", "identity_mismatch",
        "registration_password_create_rejected", "registration_password_unconfirmed",
        "registration_auth_state_unrecognized", "registration_session_invalid_response",
        "registration_route_close_failed",
        "registration_identity_verification_required",
        "registration_profile_submission_unresolved",
        "user_register_continue_url_missing",
    }:
        cause_code = password_entry_cause
    if password_entry_cause.startswith("sentinel_rs_"):
        # Rust 内核已给出固定形态；保留内核自身的分类，不退回通用
        # registration_failed，否则失败诊断会丢成“原因未分类”。
        kernel_diagnostics = str(getattr(exc, "diagnostics", "") or "")
        cause_code = (
            "sentinel_rs_otp_timeout"
            if password_entry_cause == "sentinel_rs_registration_failed"
            and ("no_code" in kernel_diagnostics or "暂未收到验证码" in kernel_diagnostics)
            else password_entry_cause
        )
        if cause_code == "sentinel_rs_otp_timeout" and not registration_diagnostics:
            registration_diagnostics = {
                "operation": "mailbox_wait", "failure_stage": "email_otp",
                "otp_received": False, "failure_kind": "no_mail",
            }
    missing_module = str(getattr(exc, "name", "") or "")
    if isinstance(exc, ModuleNotFoundError) and len(missing_module) <= 160 and re.fullmatch(
        r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*",
        missing_module,
    ):
        cause_code = "python_module_missing"
        error = f"{_label} 缺少 Python 依赖：{missing_module}"
    else:
        error = _safe_protocol_registration_error(exc, cause_code)
    from core.registration.errors import kernel_failure_summary

    kernel_summary = kernel_failure_summary(getattr(exc, "diagnostics", ""))
    if kernel_summary and not error.startswith(kernel_summary):
        # 任务错误只保留前 500 字；把具体原因放最前面，避免被截断成“内核失败”。
        error = f"{kernel_summary}：{error}"
    if salvaged_core:
        error = f"{error}，核心账号已保存，未完成的后处理可单独补跑"
    if getattr(exc, "password_salvaged", False) is True:
        # 内核已把密码落库却失败；保留提示，让操作人能拿这个密码继续。
        error = f"{error}；内核生成的密码已保存，可用支持续跑的内核继续"
    try:
        if isinstance(exc, AccountUnusableError):
            mark_email_permanently_unusable(
                email,
                source=selected_source,
                note=f"上游明确确认账号永久失效：{error[:180]}",
            )
        else:
            retain_email(
                email,
                source=selected_source,
                note=f"开源协议注册中途失败，保留原任务身份：{error[:180]}",
            )
    except Exception:
        logger.exception("开源protocol-2 邮箱状态收口失败")
    return {
        "success": True if salvaged_core else False,
        **({"registration_success": True, "partial_success": True,
            "postprocess_success": False,
            "access_token": saved_access_token}
           if salvaged_core else {}),
        "core_persisted": bool(account_id),
        "email": email,
        "account_id": account_id,
        "request_unknown": request_unknown,
        "manual_reconcile": manual_reconcile,
        "registration_pending": False if salvaged_core else bool(request_unknown and flow_result is None),
        "register_response_confirmed": core_persistence_started or (
            request_unknown and exc.register_response_confirmed
        ),
        "remote_identity": "new" if salvaged_core else "existing" if manual_reconcile else "unknown",
        "remote_identity_state": "confirmed" if manual_reconcile or salvaged_core else "request_unknown" if request_unknown else "not_started",
        "remote_account_state": "confirmed" if manual_reconcile or salvaged_core else "request_unknown" if request_unknown else "not_started",
        "error_code": "manual_reconcile" if manual_reconcile else "request_unknown" if request_unknown else "registration_failed",
        "cause_code": "remote_identity_existing" if manual_reconcile else cause_code,
        **({"cause_diagnostics": exc.cause_diagnostics} if request_unknown and exc.cause_diagnostics else {}),
        **({"registration_diagnostics": registration_diagnostics} if registration_diagnostics else {}),
        **({"route_failure": asdict(exc.route_failure)} if getattr(exc, "route_failure", None) is not None else {}),
        **({"route_recovery_blocked": True} if getattr(exc, "route_recovery_blocked", False) is True else {}),
        **({"registration_recovery_audit": audit}
           if (audit := safe_registration_recovery_audit(getattr(exc, "registration_recovery_audit", None))) else {}),
        "error": error,
    }
