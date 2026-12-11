"""注册的固定原因码、设备快照细因及安全诊断。"""
from __future__ import annotations

from typing import Any

from .mailbox import _BUTLER_RECIPIENT_CAUSES, _OTP_PAGE_NETWORK_CAUSES

_DEVICE_REPLAY_CAUSE_DETAILS: dict[str, tuple[str, str]] = {
    "registration_snapshot_missing": ("SYS-DEVICE-001", "严格设备重放缺少注册设备快照"),
    "registration_snapshot_read_failed": ("SYS-DEVICE-002", "注册设备快照读取失败"),
    "registration_snapshot_binding_mismatch": ("SYS-DEVICE-003", "注册设备快照与账号绑定不一致"),
    "registration_snapshot_source_mismatch": ("SYS-DEVICE-004", "注册设备快照来源与账号注册驱动不一致"),
    "registration_snapshot_incomplete": ("SYS-DEVICE-005", "注册设备快照缺少严格重放所需字段"),
    "registration_snapshot_invalid": ("SYS-DEVICE-006", "注册设备快照格式无效"),
    "registration_snapshot_provenance_missing": ("SYS-DEVICE-007", "注册设备快照缺少可核验来源标记"),
    "registration_vm_observation_unavailable": ("SYS-DEVICE-008", "注册来源 VM 观察证据不可用"),
    "registration_vm_source_scope_unavailable": ("SYS-DEVICE-009", "注册来源 VM 观察范围或执行状态不可用"),
    "registration_vm_fields_unavailable": ("SYS-DEVICE-010", "注册来源 VM 观察缺少设备字段"),
    "registration_vm_source_driver_unsupported": ("SYS-DEVICE-011", "注册来源驱动不支持 VM 设备证据"),
    "device_replay_snapshot_ineligible": ("SYS-DEVICE-012", "注册设备快照不满足严格重放条件"),
    "recovery_source_binding_missing": ("SYS-DEVICE-013", "密码恢复缺少原注册设备来源绑定"),
    "recovery_source_binding_conflict": ("SYS-DEVICE-014", "密码恢复来源绑定与原注册设备证据冲突"),
    "recovery_source_binding_invalid": ("SYS-DEVICE-015", "密码恢复来源绑定格式无效"),
    "device_replay_mode_invalid": ("SYS-DEVICE-016", "设备证据重放模式无效"),
    "device_replay_transport_unavailable": ("SYS-DEVICE-017", "严格设备重放传输依赖不可用"),
    "device_replay_transport_version_unsupported": ("SYS-DEVICE-018", "严格设备重放传输版本不受支持"),
    "device_replay_emulation_unsupported": ("SYS-DEVICE-019", "严格设备重放模拟配置不受支持"),
    "device_replay_transport_reset_requires_reopen": ("SYS-DEVICE-020", "严格设备重放传输被重置，需要重新建立会话"),
    "device_replay_timezone_unsupported": ("SYS-DEVICE-021", "严格设备重放时区配置不受支持"),
    "device_replay_account_binding_mismatch": ("SYS-DEVICE-022", "严格设备重放账号绑定不一致"),
    "device_replay_device_id_mismatch": ("SYS-DEVICE-023", "严格设备重放设备标识不一致"),
    "device_replay_device_cookie_unobserved": ("SYS-DEVICE-024", "严格设备重放未观察到设备 Cookie"),
    "device_replay_device_cookie_mismatch": ("SYS-DEVICE-025", "严格设备重放设备 Cookie 不一致"),
    "device_replay_device_cookie_missing": ("SYS-DEVICE-026", "严格设备重放缺少受信任域设备 Cookie"),
    "device_replay_sentinel_failed": ("SYS-DEVICE-027", "严格设备重放 Sentinel 设备校验失败"),
    "device_replay_vm_probe_unavailable": ("SYS-DEVICE-028", "严格设备重放 VM 探针不可用"),
    "device_replay_vm_probe_failed": ("SYS-DEVICE-029", "严格设备重放 VM 探针执行失败"),
    "device_replay_vm_probe_invalid_response": ("SYS-DEVICE-030", "严格设备重放 VM 探针响应无效"),
    "device_replay_probe_session_mismatch": ("SYS-DEVICE-031", "设备重放探针会话与注册快照不一致"),
    "device_replay_probe_transport_mismatch": ("SYS-DEVICE-032", "设备重放探针传输与严格会话不一致"),
    "device_replay_probe_emulation_mismatch": ("SYS-DEVICE-033", "设备重放探针模拟配置与严格会话不一致"),
    "device_replay_password_missing": ("SYS-DEVICE-034", "设备重放缺少待验证密码"),
    "device_replay_password_not_submitted": ("SYS-DEVICE-035", "设备重放未提交密码验证"),
    "device_replay_authenticated_session_missing": ("SYS-DEVICE-036", "设备重放认证后缺少可核验会话"),
    "registration_driver_missing": ("SYS-DEVICE-037", "账号缺少可核验的注册设备来源驱动"),
    "registration_driver_not_supported": ("SYS-DEVICE-038", "账号注册设备来源驱动不支持严格设备重放"),
}


# 注册驱动可以写入 Run 的固定原因码；拒绝从异常正文推断或透传任意字符串。
REGISTRATION_REQUEST_UNKNOWN_CAUSE_CODES = frozenset({
    "account_create_invalid_state",
    "account_create_user_already_exists",
    "user_register_result_unknown",
    "registration_checkpoint_failed",
    "registration_route_close_failed",
    "user_register_continue_url_missing",
    "email_otp_send_rejected",
    "email_otp_send_failed",
    "email_otp_send_unconfirmed",
    "email_otp_send_no_response",
    "email_otp_send_unknown",
    "email_otp_no_mail",
    "email_otp_mailbox_failed",
    "email_resource_expired",
    "email_resource_expiry_invalid",
    "email_resource_read_failed",
    "email_resource_invalid",
    "password_entry_navigation_failed",
    "password_entry_navigation_timeout",
    "password_entry_not_offered",
    "registration_password_entry_unavailable",
    "registration_password_create_rejected",
    "registration_password_unconfirmed",
    "registration_auth_state_unrecognized",
    "registration_session_invalid_response",
    "registration_profile_submission_unresolved",
    "registration_identity_verification_required",
    "identity_mismatch",
    *_BUTLER_RECIPIENT_CAUSES,
    *_OTP_PAGE_NETWORK_CAUSES,
    "post_register_failure",
    "protocol_preauth_transport_failed",
    "protocol_post_otp_transport_failed",
    "protocol_auth_transport_failed",
    "protocol_unmapped_request_transport_failed",
    "protocol_auth_rejected_before_password",
    "protocol_auth_http_failed",
    "protocol_session_incomplete",
    "protocol_failure_evidence_missing",
})


_REGISTRATION_DIAGNOSTIC_OPERATIONS = frozenset({
    "preauth", "email_submit", "password_submit", "otp_send", "otp_validate", "profile_submit",
    "callback", "session", "auth_session", "mailbox_wait", "other",
})
_REGISTRATION_DIAGNOSTIC_STAGES = frozenset({
    "browser", "submit_email", "auth_redirect", "password", "login_password", "email_otp", "profile", "token",
})
_REGISTRATION_DIAGNOSTIC_FAILURE_KINDS = frozenset({
    "transport_error", "http_error", "invalid_response", "missing_session", "no_mail", "mailbox_error", "unknown",
})
_REGISTRATION_REQUEST_METHODS = frozenset({"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS", "OTHER"})
_REGISTRATION_REQUEST_HOST_CLASSES = frozenset({"auth", "chatgpt", "sentinel", "other", "invalid"})
_REGISTRATION_REQUEST_PATH_CLASSES = frozenset({
    "preauth", "email_submit", "password_create", "password_verify", "otp_send", "otp_validate",
    "profile_submit", "callback", "session", "auth_session", "twofa_enroll", "twofa_activate",
    "unmapped", "invalid",
})
_REGISTRATION_EXCEPTION_TYPES = frozenset({
    "Exception", "RuntimeError", "ValueError", "TypeError", "KeyError", "AttributeError", "JSONDecodeError",
    "TimeoutError", "Timeout", "ReadTimeout", "ConnectTimeout", "RequestTimeout", "TimeoutException",
    "ConnectionError", "ConnectionResetError", "ConnectionAbortedError", "BrokenPipeError", "OSError",
    "SSLError", "SSLCertVerificationError", "CertificateError", "TlsError", "ProxyConnectionError", "ProxyError",
    "HTTPError", "HTTPStatusError", "RequestException", "RequestError", "TransportError", "ProtocolError",
    "ConnectError", "ReadError", "WriteError", "ConnectTimeoutError", "ReadTimeoutError", "ProtocolOssRequestUnknown",
    "EmailButlerClientError", "GenericApiMailError",
})


def safe_registration_diagnostics(value: object) -> dict[str, Any]:
    """只保留固定请求与进度事实，不信任异常正文或任意属性字符串。"""
    if not isinstance(value, dict):
        return {}
    result: dict[str, Any] = {}
    for key, allowed in (
        ("operation", _REGISTRATION_DIAGNOSTIC_OPERATIONS),
        ("failure_kind", _REGISTRATION_DIAGNOSTIC_FAILURE_KINDS),
        ("failure_stage", _REGISTRATION_DIAGNOSTIC_STAGES),
        ("last_confirmed_stage", _REGISTRATION_DIAGNOSTIC_STAGES | {""}),
        ("request_method", _REGISTRATION_REQUEST_METHODS),
        ("request_host_class", _REGISTRATION_REQUEST_HOST_CLASSES),
        ("request_path_class", _REGISTRATION_REQUEST_PATH_CLASSES),
    ):
        item = value.get(key)
        if isinstance(item, str) and item in allowed:
            result[key] = item
    status = value.get("http_status")
    if type(status) is int and 100 <= status <= 599:
        result["http_status"] = status
    if isinstance(value.get("auth_error"), dict):
        from core.network.response_diagnostics import safe_auth_error

        auth_error = safe_auth_error(value["auth_error"])
        if auth_error:
            result["auth_error"] = auth_error
    for key in ("otp_received", "profile_confirmed"):
        if type(value.get(key)) is bool:
            result[key] = value[key]
    mailbox_code = value.get("mailbox_error_code")
    if isinstance(mailbox_code, str) and mailbox_code in (_BUTLER_RECIPIENT_CAUSES.keys() | {
        "inbound_request_failed", "invalid_key", "email_otp_no_mail", "email_resource_read_failed",
        "email_resource_expired", "email_resource_expiry_invalid", "email_resource_invalid",
    }):
        result["mailbox_error_code"] = mailbox_code
    exception_type = value.get("exception_type")
    if isinstance(exception_type, str):
        result["exception_type"] = exception_type if exception_type in _REGISTRATION_EXCEPTION_TYPES else "Exception"
    chain = value.get("exception_chain")
    if isinstance(chain, (list, tuple)):
        result["exception_chain"] = [
            item if isinstance(item, str) and item in _REGISTRATION_EXCEPTION_TYPES else "Exception"
            for item in chain[:8]
        ]
    return result


def registration_diagnostic_cause_code(value: object) -> str:
    """同一次失败请求的受控证据决定原因，较早响应不参与推断。"""
    diagnostics = safe_registration_diagnostics(value)
    if not diagnostics:
        return ""
    operation = diagnostics.get("operation")
    kind = diagnostics.get("failure_kind")
    status = diagnostics.get("http_status")
    if operation == "mailbox_wait" and diagnostics.get("otp_received") is False:
        if kind == "no_mail" and status in {None, 408}:
            return "email_otp_no_mail"
        if kind in {"no_mail", "mailbox_error"}:
            mailbox_code = diagnostics.get("mailbox_error_code")
            if mailbox_code in _BUTLER_RECIPIENT_CAUSES and mailbox_code != "inbound_code_timeout":
                return mailbox_code
            if mailbox_code in {"email_resource_read_failed", "email_resource_expired", "email_resource_expiry_invalid",
                                "email_resource_invalid"}:
                return mailbox_code
            return "email_otp_mailbox_failed"
    if kind == "http_error" and operation == "profile_submit":
        code = diagnostics.get("auth_error", {}).get("code")
        if status == 409 and code == "invalid_state":
            return "account_create_invalid_state"
        if status == 400 and code == "user_already_exists":
            return "account_create_user_already_exists"
    if (kind == "transport_error" and operation == "other"
            and diagnostics.get("request_host_class") in {"auth", "chatgpt", "sentinel"}
            and diagnostics.get("request_path_class") == "unmapped"):
        return "protocol_unmapped_request_transport_failed"
    if kind == "transport_error" and operation not in {None, "other"}:
        if diagnostics.get("otp_received") is True:
            return "protocol_post_otp_transport_failed"
        if operation == "preauth":
            return "protocol_preauth_transport_failed"
        return "protocol_auth_transport_failed"
    if kind == "http_error" and isinstance(status, int) and 400 <= status <= 599:
        if (status < 500 and operation in {"email_submit", "password_submit", "auth_session"}
                and diagnostics.get("last_confirmed_stage") in {"", "browser", "submit_email", "auth_redirect"}
                and diagnostics.get("failure_stage") in {"submit_email", "auth_redirect", "password", "login_password"}):
            return "protocol_auth_rejected_before_password"
        return "protocol_auth_http_failed"
    if diagnostics.get("profile_confirmed") is True:
        return "protocol_session_incomplete"
    return "protocol_failure_evidence_missing"
