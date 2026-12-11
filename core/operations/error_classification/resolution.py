"""按原有优先级选择具体原因和匹配的失败阶段。"""
from __future__ import annotations

import re
from typing import Any

from core.accounts.liveness.roxy.refresh_errors import roxy_login_failure_code

from .auth_diagnostics import _AT_CALLBACK_CAUSE_CODES, _team_auth_diagnostic_cause
from .cause_catalog import _CAUSE_DETAILS
from .codes import TaskErrorCode
from .historical_causes import (
    _registration_browser_error_cause,
    _sentinel_rs_error_cause,
    _stored_specific_error_cause,
)
from .mailbox import _BUTLER_RECIPIENT_CAUSES, _BUTLER_V2_SCOPED_CAUSES
from .projection import _DISPLAY_CODES
from .structured_causes import _specific_error_cause
from .team import _TEAM_CAUSE_DETAILS

# 旧记录的正文匹配优先选择最长原因码。同长度仍按原因表的顺序处理。
# 前瞻允许后续位置继续匹配，整词边界仍由同一组 Unicode 规则判定。
_LEGACY_TEXT_CAUSE_ORDER = {
    code: index for index, code in enumerate(sorted(_CAUSE_DETAILS, key=len, reverse=True))
    if code not in {"auth_cloudflare_challenge", "email_otp_code_rejected", "auth_route_rejected"}
    and code not in _TEAM_CAUSE_DETAILS
}
_LEGACY_TEXT_CAUSE_PATTERN = re.compile(
    r"(?<!\w)(?=(" + "|".join(re.escape(code) for code in _LEGACY_TEXT_CAUSE_ORDER) + r")(?!\w))"
)


def _resolve_error_cause(
    raw: str, *, task_type: str, task_status: str, stage: str, error_code: str,
    summary_data: dict[str, Any],
) -> tuple[dict[str, str] | None, str]:
    """按现有优先级选择具体原因及其证据能确定的失败阶段。"""
    cause = _stored_specific_error_cause(raw, task_type, summary_data, error_code=error_code) or _specific_error_cause(
        summary_data, task_type=task_type,
    )
    cause = _team_auth_diagnostic_cause(summary_data, task_type=task_type, error_code=error_code) or cause
    if cause is None and str(task_type or "").startswith("team_"):
        saved_error = summary_data.get("error_info")
        for saved_code in (
            summary_data.get("error_code"),
            saved_error.get("code") if isinstance(saved_error, dict) else None,
        ):
            if isinstance(saved_code, str) and saved_code in _TEAM_CAUSE_DETAILS:
                # 历史顶层字段可能已降为 external.network，原 Team 原因仍在结果摘要内。
                cause = _specific_error_cause({**summary_data, "cause_code": saved_code}, task_type=task_type)
                break
    if str(task_type or "").strip().lower() in {"registration", "registration_resume"}:
        from core.registration.route_recovery import result_route_failure

        route_failure = result_route_failure(summary_data)
        if route_failure is not None and route_failure.http_status == 403:
            labels = {
                "preauth": "认证准备", "email_submit": "邮箱认证", "password_create": "密码创建",
                "password_verify": "密码校验", "password_submit": "密码提交", "otp_send": "验证码发送",
                "otp_validate": "验证码校验", "profile_submit": "资料提交", "callback": "认证回调",
                "session": "登录态读取", "auth_session": "认证状态读取",
                "twofa_enroll": "2FA 登记", "twofa_activate": "2FA 激活",
            }
            cause = {
                **(cause or {"cause_code": "protocol_auth_http_failed"}),
                "cause_display_code": "NET-REG-403",
                "cause_summary": f"{labels.get(route_failure.operation, '注册认证')}返回 HTTP 403，线路恢复未完成",
            }
    if cause is None and str(error_code or "").strip() in _CAUSE_DETAILS:
        cause = _specific_error_cause({**summary_data, "cause_code": str(error_code).strip()}, task_type=task_type)
    if cause and cause["cause_code"] == "email_otp_evidence_missing":
        # 阶段兜底只补充缺失信息；调用方保存的明确错误码始终优先。
        explicit_code = str(error_code or "").strip()
        if explicit_code in _CAUSE_DETAILS and explicit_code != "protocol_failure_evidence_missing":
            cause = _specific_error_cause({"cause_code": explicit_code}, task_type=task_type) or cause
    if cause is None and raw.strip() == "原密码尚未确认生效" and str(task_type or "").strip().lower() in {
        "registration", "registration_resume", "twofa_retry", "account_setup_retry",
    }:
        cause = _specific_error_cause({"cause_code": "registration_password_unconfirmed"}, task_type=task_type)
    auth_diagnostics = summary_data.get("auth_diagnostics")
    if (
        str(task_type or "").strip().lower() in {"token_refresh", "live_check"}
        and str(task_status or "").strip().lower() in {
            "failed", "attention_required", "request_unknown", "deactivated", "partial_success",
            "interrupted", "stopped", "cancelled",
        }
        and isinstance(auth_diagnostics, dict)
        and (
            auth_diagnostics.get("operation") in {"mfa_verify", "mfa_issue_challenge"}
            or (
                auth_diagnostics.get("operation") == "password_email_fallback"
                and auth_diagnostics.get("cause_operation") == "mfa_verify"
            )
        )
    ):
        stage = "mfa_challenge"
    if cause is None and 'butler' in raw.lower():
        for mailbox_code in sorted(_BUTLER_V2_SCOPED_CAUSES, key=len, reverse=True):
            if str(error_code) == mailbox_code or re.search(r'(?<![a-z0-9_])' + re.escape(mailbox_code) + r'(?![a-z0-9_])', raw):
                display, detail = _BUTLER_RECIPIENT_CAUSES[mailbox_code]
                cause = {'cause_code': mailbox_code, 'cause_display_code': display, 'cause_summary': detail}
                break
    if cause is None and re.search(r"\bKeyError\s*:\s*['\"]?schema 未定义字段:\s*[A-Z][A-Z0-9_]*", raw):
        cause = _specific_error_cause({"cause_code": "local_config_schema_mismatch"})
    if (
        cause is None and str(task_type or "").strip().lower() == "codex_retry"
        and raw.removeprefix("RuntimeError: ").startswith("未找到 Node 可执行文件，请确认已安装 Node.js 并加入 PATH，")
    ):
        cause = {
            "cause_code": TaskErrorCode.CONFIGURATION.value,
            "cause_display_code": _DISPLAY_CODES[TaskErrorCode.CONFIGURATION.value],
            "cause_summary": "授权后台运行环境找不到 Node.js",
        }
        if stage in {"", "event", "unknown", "complete", "result", "network", "network_route"}:
            stage = "login"
    if cause is None and (str(error_code).startswith(("roxy_", "email_derivation_", "email_resource_", "password_setup_", "sentinel_rs_"))
                          or str(error_code) in _BUTLER_RECIPIENT_CAUSES
                          or str(error_code) in _AT_CALLBACK_CAUSE_CODES):
        cause = _specific_error_cause({"cause_code": error_code}, task_type=task_type)
    if cause is None and raw:
        # 精确响应原因仍要求结构化证据，旧授权路由原文交给 HTTP 状态分类。
        candidate = min(
            (match[1] for match in _LEGACY_TEXT_CAUSE_PATTERN.finditer(raw)),
            key=_LEGACY_TEXT_CAUSE_ORDER.__getitem__,
            default=None,
        )
        if candidate is not None:
            cause = _specific_error_cause({"cause_code": candidate}, task_type=task_type)
    if (
        str(task_type or "").strip().lower() in {"token_refresh", "live_check"}
        and (cause is None or cause["cause_code"] == "roxy_login_failed")
        and ((cause or {}).get("cause_code") == "roxy_login_failed" or raw.startswith("Roxy "))
    ):
        # 只细化通用 Roxy 登录失败，明确原因码、HTTP 诊断和代理错误仍优先。
        explicit_cause = _specific_error_cause({"cause_code": error_code}, task_type=task_type)
        if explicit_cause and explicit_cause["cause_code"] != "roxy_login_failed":
            cause = explicit_cause
        elif str(error_code or "").strip() in {"", "roxy_login_failed", "request_unknown", "unknown.unclassified"}:
            if any(marker in raw for marker in ("ERR_TUNNEL_CONNECTION_FAILED", "ERR_PROXY_CONNECTION_FAILED")):
                cause = _specific_error_cause({"cause_code": "roxy_proxy_tunnel_failed"}, task_type=task_type)
            else:
                login_cause = roxy_login_failure_code(raw)
                if login_cause:
                    cause = _specific_error_cause({"cause_code": login_cause}, task_type=task_type)
    if cause is None:
        cause = _registration_browser_error_cause(raw, task_type=task_type)
    if cause is None:
        cause = _sentinel_rs_error_cause(raw)
        if cause is not None and cause["cause_code"] == "sentinel_rs_otp_timeout":
            # 内核诊断已证明失败发生在取码等待；进度阶段可能仍停在认证阶段。
            stage = "email_otp"
    return cause, stage
