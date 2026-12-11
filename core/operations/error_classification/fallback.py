"""失败位置以及缺少诊断或远端回执时的错误原因。"""
from __future__ import annotations

from typing import Any

from core.operations.stages import STAGES, normalize_stage

from .registration import safe_registration_diagnostics

_RECEIPT_TASK_LABELS = {
    "registration": ("OA-REG-RECEIPT", "注册"),
    "registration_resume": ("OA-REG-RESUME-RECEIPT", "继续注册"),
    "token_refresh": ("AUTH-REFRESH-RECEIPT", "AT 刷新"),
    "live_check": ("AUTH-LIVE-RECEIPT", "账号查活"),
    "codex_retry": ("AUTH-CODEX-RECEIPT", "Codex 授权"),
    "codex_token_refresh": ("AUTH-CODEX-REFRESH-RECEIPT", "Codex Token 刷新"),
    "twofa_retry": ("AUTH-MFA-RECEIPT", "2FA 补跑"),
    "twofa_setup": ("AUTH-MFA-SETUP-RECEIPT", "2FA 设置"),
    "twofa_change": ("AUTH-MFA-CHANGE-RECEIPT", "2FA 修改"),
    "password_setup": ("AUTH-PWD-SETUP-RECEIPT", "密码设置"),
    "password_change": ("AUTH-PWD-CHANGE-RECEIPT", "密码修改"),
    "password_reset_required": ("AUTH-PWD-RESET-RECEIPT", "登录后重置密码"),
    "account_completion": ("ACCT-COMPLETE-RECEIPT", "账号补全"),
    "account_setup_retry": ("ACCT-SETUP-RECEIPT", "账号配置补跑"),
    "email_change": ("OA-EMAIL-RECEIPT", "邮箱换绑"),
    "plan_check": ("OA-PLAN-RECEIPT", "套餐查询"),
    "deactivation_mail": ("MAIL-SCAN-RECEIPT", "停用邮件检查"),
}


_AUTH_OPERATION_STAGES = {
    "network_preflight": "network",
    "password_sentinel": "login_password",
    "password_verify": "login_password",
    "mfa_issue_challenge": "mfa_challenge",
    "mfa_verify": "mfa_challenge",
    "email_otp": "email_otp",
    "email_otp_send": "email_otp",
    "email_otp_validate": "email_otp",
    "oauth_callback": "callback",
    "session_fetch": "token",
    "profile_submit": "profile",
    "phone_send": "phone_otp",
    "phone_validate": "phone_otp",
    "phone_wait": "phone_otp",
    "phone_provider": "phone_acquire",
}
_RESULT_STAGES = {"result", "complete", "queued", "interrupted"}


def _failure_stage(stage: str, summary: dict[str, Any]) -> str:
    """优先使用持久化失败位置，终态收口和任意诊断字符串不作为失败阶段。"""
    saved = normalize_stage(str(summary.get("failure_stage") or ""))
    if saved in STAGES and saved not in _RESULT_STAGES:
        return saved
    current = normalize_stage(stage) if stage else ""
    if current in STAGES and current not in _RESULT_STAGES:
        return current
    for key in ("auth_diagnostics", "cause_diagnostics"):
        diagnostic = summary.get(key)
        if isinstance(diagnostic, dict):
            operation = diagnostic.get("cause_operation") or diagnostic.get("operation")
            if isinstance(operation, str) and operation in _AUTH_OPERATION_STAGES:
                return _AUTH_OPERATION_STAGES[operation]
    registration = safe_registration_diagnostics(summary.get("registration_diagnostics"))
    saved = str(registration.get("failure_stage") or "")
    if saved in STAGES and saved not in _RESULT_STAGES:
        return saved
    return current if current in STAGES else ""


def _failure_diagnostics_missing_cause(
    *, stage: str, task_type: str,
) -> dict[str, str]:
    """将诊断记录缺失归到实际阶段，不假定上游错误或远端请求结果。"""
    stage_key = normalize_stage(stage) if stage else ""
    if stage_key in STAGES and stage_key not in _RESULT_STAGES:
        return {
            "cause_code": f"{stage_key}_failure_diagnostics_missing",
            "cause_display_code": f"SYS-DIAG-{stage_key.upper().replace('_', '-')}",
            "cause_summary": f"{STAGES[stage_key]['label']}阶段失败，诊断记录缺少错误细项",
        }
    task_key = str(task_type or "").strip().lower()
    if task_key in _RECEIPT_TASK_LABELS:
        _, label = _RECEIPT_TASK_LABELS[task_key]
        return {
            "cause_code": f"{task_key}_failure_diagnostics_missing",
            "cause_display_code": f"SYS-DIAG-{task_key.upper().replace('_', '-')}",
            "cause_summary": f"{label}任务失败，诊断记录缺少错误细项",
        }
    return {
        "cause_code": "task_failure_diagnostics_missing",
        "cause_display_code": "SYS-DIAG-001",
        "cause_summary": "任务失败，诊断记录缺少错误细项",
    }


def _receipt_missing_cause(
    *, stage: str, task_type: str, summary: dict[str, Any],
) -> dict[str, str]:
    """历史记录没有细项时只说已知任务或阶段，不从待核验状态猜测根因。"""
    stage_key = normalize_stage(stage) if stage else ""
    if stage_key in STAGES and stage_key not in {"result", "complete", "queued", "interrupted"}:
        display_code, label = {
            "login_password": ("AUTH-PWD-RECEIPT", "密码验证"),
            "email_otp": ("MAIL-OTP-RECEIPT", "邮箱验证"),
            "mfa_challenge": ("AUTH-MFA-RECEIPT", "MFA 验证"),
            "login_mfa": ("AUTH-MFA-RECEIPT", "MFA 验证"),
        }.get(stage_key, (f"STAGE-{stage_key.upper().replace('_', '-')}-RECEIPT", STAGES[stage_key]["label"]))
        return {
            "cause_code": f"{stage_key}_receipt_missing", "cause_display_code": display_code,
            "cause_summary": f"{label}阶段未保留回执或失败细项",
        }
    category = str(summary.get("error_category") or "").strip()
    if category in {"auth", "email"}:
        display_code, label = {
            "auth": ("AUTH-RECEIPT", "登录认证"),
            "email": ("MAIL-RECEIPT", "邮箱验证"),
        }[category]
        return {
            "cause_code": f"{category}_receipt_missing", "cause_display_code": display_code,
            "cause_summary": f"{label}阶段未保留回执或失败细项",
        }
    task_key = str(task_type or "").strip().lower()
    if task_key in _RECEIPT_TASK_LABELS:
        display_code, label = _RECEIPT_TASK_LABELS[task_key]
        return {
            "cause_code": f"{task_key}_receipt_missing", "cause_display_code": display_code,
            "cause_summary": f"{label}任务未保留回执或失败细项",
        }
    return {
        "cause_code": "task_receipt_missing", "cause_display_code": "TASK-RECEIPT-000",
        "cause_summary": "任务未保留回执或失败细项",
    }
