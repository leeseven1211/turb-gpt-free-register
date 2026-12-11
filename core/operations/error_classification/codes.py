"""任务错误码及远端结果待核对的兼容读取。"""
from __future__ import annotations

from enum import Enum
from typing import Any


class TaskErrorCode(str, Enum):
    """任务层共享的稳定错误码，不携带远端原文或敏感上下文。"""

    CONFIGURATION = "configuration.missing"
    BROWSER_UNAVAILABLE = "browser_unavailable_on_deployment"
    USER_INTERRUPTED = "user.interrupted"
    SERVICE_INTERRUPTED = "service.interrupted"
    EXTERNAL_PROXY = "external.proxy"
    EXTERNAL_ROXY_CAPACITY = "external.roxy_capacity"
    EXTERNAL_ROXY = "external.roxy"
    EXTERNAL_EMAIL = "external.email"
    EXTERNAL_EMAIL_EMAIL_BUTLER_PREPARE = "external.email.email_butler_prepare"
    EXTERNAL_EMAIL_SERVICE_UNAVAILABLE = "external.email.service_unavailable"
    EXTERNAL_EMAIL_ACCOUNT_MISSING = "external.email.account_missing"
    EXTERNAL_OPENAI = "external.openai"
    EXTERNAL_OPENAI_ACCOUNT_CREATION_REJECTED = "external.openai.account_creation_rejected"
    EXTERNAL_OPENAI_REGISTRATION_REJECTED = "external.openai.registration_rejected"
    EXTERNAL_OPENAI_CREDENTIAL_EXPIRED = "external.openai.credential_expired"
    EXTERNAL_OPENAI_AUTH_REAUTH_REQUIRED = "external.openai.auth_reauth_required"
    EXTERNAL_OPENAI_AUTH_ROUTE_REJECTED = "external.openai.auth_route_rejected"
    EXTERNAL_OPENAI_PLAN_FORBIDDEN = "external.openai.plan_forbidden"
    EXTERNAL_OPENAI_EMAIL_CHANGE_ACCOUNT_TOO_NEW = "external.openai.email_change_account_too_new"
    EXTERNAL_OPENAI_EMAIL_CHANGE_FORBIDDEN = "external.openai.email_change_forbidden"
    EXTERNAL_OPENAI_EMAIL_CHANGE_RECENT_LOGIN = "external.openai.email_change_recent_login"
    EXTERNAL_OPENAI_EMAIL_CHANGE_REJECTED = "external.openai.email_change_rejected"
    EXTERNAL_OPENAI_EMAIL_CHANGE_INCOMPLETE = "external.openai.email_change_incomplete"
    EXTERNAL_OPENAI_EMAIL_CHANGE_FAILED = "external.openai.email_change_failed"
    EXTERNAL_OPENAI_EMAIL_DOMAIN_REJECTED = "external.openai.email_domain_rejected"
    EXTERNAL_NETWORK_MFA_TRANSPORT = "external.network.mfa_transport"
    EXTERNAL_NETWORK_REGISTRATION_TIMEOUT = "external.network.registration_timeout"
    EXTERNAL_NETWORK = "external.network"
    ACCOUNT_DEACTIVATED = "account.deactivated"
    ACCOUNT_EMAIL_ALREADY_USED = "account.email_already_used"
    ACCOUNT_EMAIL_MATCHES_CURRENT = "account.email_matches_current"
    INTERNAL_STORAGE = "internal.storage"
    INTERNAL_CODE = "internal.code"
    INTERNAL_BROWSER = "internal.browser"
    INTERNAL_REQUEST_PREPARE = "internal.request_prepare"
    WORKFLOW_VERIFICATION = "workflow.verification"
    WORKFLOW_PAGE_STATE = "workflow.page_state"
    WORKFLOW_PASSWORD_ENTRY_NOT_HYDRATED = "workflow.password_entry_not_hydrated"
    WORKFLOW_PASSWORD_ENTRY_NOT_OFFERED = "workflow.password_entry_not_offered"
    WORKFLOW_PASSWORD_ENTRY_RECOVERY_EXHAUSTED = "workflow.password_entry_recovery_exhausted"
    WORKFLOW_PASSWORD_SETTINGS_ENTRY_UNAVAILABLE = "workflow.password_settings_entry_unavailable"
    WORKFLOW_RETRY_BLOCKED = "workflow.retry_blocked"
    WORKFLOW_UNSUPPORTED = "workflow.unsupported"
    TASK_PENDING = "task.pending"
    REQUEST_UNKNOWN = "request_unknown"
    UNKNOWN = "unknown.unclassified"


# Some callers use the shorter domain name; keep one enum rather than creating
# a second set of values that could drift from the task projection rules.
ErrorCode = TaskErrorCode


def stable_error_code(value: Any, *, default: str = TaskErrorCode.UNKNOWN.value) -> str:
    """从异常、mapping 或结构化步骤结果读取安全错误码。"""
    if isinstance(value, Enum):
        value = value.value
    if isinstance(value, dict):
        value = value.get("error_code") or value.get("code") or value.get("error")
    code = str(value or "").strip()
    if not code:
        return default
    return code[:120]


def is_request_unknown(value: Any) -> bool:
    """兼容读取远端回执状态；只决定恢复约束，不作为展示的主错误码。"""
    if isinstance(value, dict) and (
        value.get("request_unknown") is True
        or value.get("reconcile_required") is True
        or str(value.get("outcome") or "").strip().lower() == "request_unknown"
    ):
        return True
    return stable_error_code(value, default="").lower() in {
        "request_unknown",
        "password_result_unknown",
    }
