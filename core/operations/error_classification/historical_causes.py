"""从历史错误原文、浏览器和 Rust 内核诊断提取具体原因。"""
from __future__ import annotations

import json
import re
from typing import Any

from .registration import safe_registration_diagnostics
from .structured_causes import _specific_error_cause


def _registration_browser_error_cause(raw: str, *, task_type: str) -> dict[str, str] | None:
    """识别浏览器已记录的阶段症状，不把类名里的 Timeout 当作网络证据。"""
    task_key = str(task_type or "").strip().lower()
    registration_task_types = {"", "registration", "registration_resume"}
    account_login_task_types = {"twofa_retry", "account_setup_retry", "password_setup", "account_completion"}
    if task_key not in registration_task_types | account_login_task_types:
        return None
    markers = (
        ("ERR_TUNNEL_CONNECTION_FAILED", "roxy_proxy_tunnel_failed"),
        ("ERR_PROXY_CONNECTION_FAILED", "roxy_proxy_tunnel_failed"),
        ("_EmailSubmissionUnknown", "email_submit_unconfirmed"),
        ("_PasswordTransitionTimeout", "password_result_unknown"),
        ("password_form_not_ready:", "roxy_password_prepare_timeout"),
        ("找不到邮箱输入框/邮箱入口", "email_entry_not_ready"),
    )
    if task_key in registration_task_types:
        markers += (
            ("资料提交后的会话读取未完成", "profile_session_read_failed"),
            ("资料提交后的会话尚未确认登录态", "profile_session_unconfirmed"),
            ("资料提交后进入认证错误页", "profile_auth_error"),
            ("资料阶段进入认证错误页", "profile_auth_error"),
        )
    markers += (("邮箱提交/认证跳转超过总预算", "email_transition_timeout"),)
    if task_key in registration_task_types:
        markers += (("create_account_password_navigation_timeout", "password_entry_navigation_timeout"),)
    for marker, code in markers:
        if marker in raw:
            return _specific_error_cause({"cause_code": code})
    if re.fullmatch(
        r"(?:registration_failed:\s*)?RuntimeError:\s*浏览器导航失败：path=(?:-|/[a-z0-9/*_-]+)", raw,
    ):
        # Chrome 错误页只证明导航失败；原异常没有保存代理或 TLS 的具体细因。
        return _specific_error_cause({"cause_code": "browser_auth_navigation_failed"})
    if re.fullmatch(
        r"(?:registration_failed:\s*)?RuntimeError:\s*邮箱提交后未进入密码页/验证码页，最后状态=\{[\s\S]*\}", raw,
    ):
        return _specific_error_cause({"cause_code": "email_submit_unconfirmed"})
    if re.search(r"(?<![\w])StageTimeout(?=[:：\s]|$)", raw):
        return _specific_error_cause({"cause_code": "browser_stage_timeout"})
    return None


_SENTINEL_RS_OTP_MARKERS = (
    '"code":"no_code"',
    '"code": "no_code"',
    "暂未收到验证码",
    "还没有验证码",
    "等待邮箱验证码超时",
)


def _sentinel_rs_error_cause(raw: str) -> dict[str, str] | None:
    """识别 Rust 内核固定失败形态，不把内核诊断误归为“诊断缺失”。"""
    text = str(raw or "")
    if not text:
        return None
    if ("RegistrationProtocolIncompatible" in text or "注册协议版本不兼容" in text
            or "注册协议能力不兼容" in text or "未完成注册协议握手" in text):
        return _specific_error_cause({"cause_code": "sentinel_rs_protocol_incompatible"})
    if ("SentinelRsUnavailable" in text or "未找到 sentinel-rs 二进制" in text
            or "sentinel-rs 无法启动" in text):
        return _specific_error_cause({"cause_code": "sentinel_rs_binary_unavailable"})
    if any(marker in text for marker in (
            "mfa/enroll", "mfa/user/activate_enrollment", "2fa.enroll", "2fa.activate",
            "2FA 失败", "2FA：enroll", "2FA：activate")):
        return _specific_error_cause({"cause_code": "sentinel_rs_twofa_failed"})
    if ("registered_no_token" in text
            or "账号缺少 Access Token" in text
            or "缺少 Access Token" in text):
        # 远端账号已经建立，但内核没有写回可核验的登录态。
        return _specific_error_cause({"cause_code": "protocol_session_incomplete"})
    if "SentinelRsResultInvalid" in text:
        return _specific_error_cause({"cause_code": "sentinel_rs_result_invalid"})
    if ("user_already_exists" in text or "invalid_auth_step" in text
            or "落地判定为已有账号" in text
            or "已有账号" in text and "SentinelRs" in text):
        # 邮箱已在远端建过号：重跑注册只会再次被拒。
        return _specific_error_cause({"cause_code": "sentinel_rs_remote_account_exists"})
    if "SentinelRsFailed" in text or "sentinel-rs 注册超时" in text:
        if any(marker in text for marker in _SENTINEL_RS_OTP_MARKERS):
            return _specific_error_cause({"cause_code": "sentinel_rs_otp_timeout"})
        if "warmup" in text.lower():
            # chatgpt.com 预热失败：403 是 CF 挑战，其余按传输失败处理。
            if "403" in text:
                return _specific_error_cause({"cause_code": "auth_cloudflare_challenge"})
            return _specific_error_cause({"cause_code": "protocol_auth_transport_failed"})
        if any(marker in text for marker in ("sentinel/req", "sentinel.req", "oauth/authorize")):
            return _specific_error_cause({"cause_code": "protocol_auth_transport_failed"})
        if "email-otp/validate" in text and (
                "Wrong code" in text or "HTTP 401" in text or "验证码错误" in text):
            return _specific_error_cause({"cause_code": "email_otp_code_rejected"})
        return _specific_error_cause({"cause_code": "sentinel_rs_registration_failed"})
    return None


def _stored_specific_error_cause(raw: str, task_type: str, summary: dict[str, Any], *, error_code: str = "") -> dict[str, str] | None:
    """只使用历史记录中的固定状态或明确文本细化通用错误。"""
    task_key = str(task_type or "").strip().lower()
    lower = raw.lower()
    code = ""
    if (task_key == "codex_retry"
            and summary.get("cause_code") in (None, "")
            and not summary.get("auth_diagnostics") and not summary.get("cause_diagnostics")
            and str(error_code or "").strip() in {"", "external.openai", "request_unknown", "unknown.unclassified"}
            and re.fullmatch(
                r"(?:RuntimeError:\s*)?(?:\[Codex\]\s*)?手机号验证重试\s*[1-9]\d{0,3}\s*次仍失败"
                r"(?:（provider=(?:grizzly|l|h)）)?", raw,
            )):
        return {
            "cause_code": "codex_phone_retry_exhausted",
            "cause_display_code": "OA-PHONE-RETRY-EXHAUSTED",
            "cause_summary": "手机验证重试耗尽（历史响应详情未保留）",
        }
    diagnostics = summary.get("auth_diagnostics")
    if (task_key == "token_refresh" and isinstance(diagnostics, dict)
            and set(diagnostics) == {"operation", "failure_kind", "exception_type"}
            and not summary.get("cause_diagnostics")
            and diagnostics.get("operation") == "roxy_email_otp"
            and diagnostics.get("failure_kind") == "runtime_exception"
            and diagnostics.get("exception_type") == "EmailButlerClientError"
            and error_code in {"", "email_otp_failed"}
            and summary.get("cause_code") in {None, "", "email_otp_failed"}
            and raw == "Roxy EmailButlerClientError: inbound_code_timeout: "
                       "等待 Email Butler 验证码超时；尚未收到当前时间窗口内的验证码"):
        # 旧 Roxy 摘要丢失取码细因时，只识别原客户端生成的完整固定超时回执。
        return {"cause_code": "email_otp_failed", "cause_display_code": "MAIL-OTP-002",
                "cause_summary": "未收到新的验证码邮件"}
    mfa_network = re.fullmatch(
        r"(?:registration_failed:\s*)?(?:RuntimeError:\s*)?mfa_network_error:\s*net::"
        r"(ERR_(?:TUNNEL_CONNECTION_FAILED|PROXY_CONNECTION_FAILED|CONNECTION_RESET|"
        r"CONNECTION_CLOSED|HTTP2_PING_FAILED|NAME_NOT_RESOLVED))", raw,
    )
    if mfa_network:
        return {
            "cause_code": "mfa_network_error", "cause_display_code": "NET-MFA-PAGE",
            "cause_summary": f"MFA 页面网络传输失败（{mfa_network.group(1)}）",
        }
    if task_key in {"registration", "registration_resume"}:
        if (not isinstance(summary.get("registration_diagnostics"), dict)
                and summary.get("cause_code") in (None, "", "protocol_failure_evidence_missing")
                and error_code in ("", "request_unknown", "registration_failed", "protocol_failure_evidence_missing")):
            # 旧注册任务将受控诊断附在固定错误格式的末尾；只读取完整 JSON 中
            # 的白名单字段，不根据原始异常正文推断验证码或远端结果。
            match = re.fullmatch(
                r"(?:request_unknown:\s*)?protocol_failure_evidence_missing: "
                r"协议失败未保留足够请求证据，无法确认具体原因：[A-Za-z_][A-Za-z0-9_]{0,79} "
                r"诊断=(\{[^\n]{1,2048}\})", raw,
            )
            if match:
                try:
                    stored_diagnostics = json.loads(match.group(1))
                except (TypeError, ValueError):
                    stored_diagnostics = None
                projected = _specific_error_cause({
                    "cause_code": "protocol_failure_evidence_missing",
                    "registration_diagnostics": safe_registration_diagnostics(stored_diagnostics),
                })
                if projected and projected["cause_code"] == "email_otp_evidence_missing":
                    return projected
        if re.fullmatch(
            r"(?:request_unknown:\s*)?_EmailSubmissionUnknown: email_submit_unconfirmed: "
            r"当前认证入口尚未进入下一步，交回服务层检查线路; "
            r"auth_cloudflare_challenge: 认证入口请求返回 HTTP 403，Cloudflare 挑战阻断邮箱入口", raw,
        ):
            # 只兼容驱动在当前结构化挑战诊断仍有效时生成的完整异常，不猜测普通 403。
            return _specific_error_cause({"cause_code": "auth_cloudflare_challenge"})
        if re.search(
            r"(?:^|\n)\s*(?:registration_failed: )?"
            r"ValueError: 当前 Run 仍有未决浏览器提交，拒绝重复派发请求(?:$|\n)", raw,
        ):
            return {
                "cause_code": "local_browser_submission_conflict",
                "cause_display_code": "SYS-SUBMISSION-001",
                "cause_summary": "本地未决提交回执阻止了新动作派发",
            }
        diagnostics = safe_registration_diagnostics(summary.get("registration_diagnostics"))
        profile_disallowed = (
            diagnostics.get("operation") == "profile_submit"
            and diagnostics.get("failure_kind") == "http_error"
            and diagnostics.get("http_status") == 400
            and diagnostics.get("auth_error", {}).get("code") == "registration_disallowed"
        )
        if not profile_disallowed:
            # 兼容旧 Roxy 固定异常，只解析本动作生成的有限枚举对象。
            match = re.search(
                r"(?:^|\n)(?:RuntimeError: )?request_unknown: account_create_http_400: "
                r"资料创建接口明确返回 HTTP 400；上游错误枚举=(\{[^{}\n]{1,512}\})；"
                r"已保留原身份与密码，需沿原任务链恢复(?:$|\n)", raw,
            )
            if match:
                from core.network.response_diagnostics import auth_error_from_body

                body = match.group(1)
                auth_error = auth_error_from_body('{"error":' + body + '}')
                payload = json.loads(body) if auth_error else {}
                profile_disallowed = (
                    set(payload) <= {"code", "type", "category"}
                    and auth_error.get("code") == "registration_disallowed"
                )
        if profile_disallowed:
            return {
                "cause_code": "account_create_registration_disallowed",
                "cause_display_code": "OA-REG-DISALLOWED-001",
                "cause_summary": "上游拒绝本次注册（registration_disallowed）",
            }
    if "AuthPageError:" in raw:
        for page_code, page_message in (
            ("auth_operation_timeout", "认证页面操作超时"),
            ("auth_context_missing", "登录上下文缺失，需要重新发起登录"),
        ):
            if f"AuthPageError: {page_message}" in raw:
                return _specific_error_cause({"cause_code": page_code})
    if "local_email_inventory_empty" in lower:
        cause = _specific_error_cause({"cause_code": "local_email_inventory_empty"})
        if cause and ("email_butler" in lower or "butler" in lower):
            cause["cause_summary"] = "本地 Butler 邮箱库存为空"
        return cause
    if task_key == "plan_check" and raw.startswith("全部国家查询失败"):
        code = "plan_country_queries_failed"
    return _specific_error_cause({"cause_code": code}) if code else None
