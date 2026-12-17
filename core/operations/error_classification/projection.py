"""构造分类投影及具体原因的展示和恢复字段。"""
from __future__ import annotations

import re
from typing import Any

from core.operations.stages import normalize_stage

from .codes import TaskErrorCode
from .recovery_metadata import _ERROR_METADATA
from .team import (
    _TEAM_CAUSE_DETAILS,
    _TEAM_NON_ERROR_REASONS,
    _TEAM_RECEIPT_MISSING_CAUSES,
    _TEAM_REMOTE_WAIT_REASONS,
)

_COARSE_PROJECTED_ERROR_CODES = {
    TaskErrorCode.EXTERNAL_EMAIL.value,
    TaskErrorCode.EXTERNAL_OPENAI.value,
    TaskErrorCode.UNKNOWN.value,
    TaskErrorCode.REQUEST_UNKNOWN.value,
}


_DISPLAY_CODES = {
    "browser_unavailable_on_deployment": "DEPLOY-BROWSER-001",
    "configuration.missing": "CFG-001",
    "user.interrupted": "USR-001",
    "service.interrupted": "SYS-002",
    "account.deactivated": "ACCT-001",
    "account.email_already_used": "ACCT-003",
    "account.email_matches_current": "ACCT-004",
    "task.pending": "STATE-001",
    "external.proxy": "PROXY-001",
    "external.roxy_capacity": "ROXY-002",
    "external.roxy": "ROXY-001",
    "external.email": "MAIL-001",
    "external.email.email_butler_prepare": "MAIL-004",
    "external.email.service_unavailable": "MAIL-002",
    "external.email.account_missing": "MAIL-003",
    "external.openai": "OA-000",
    "external.openai.account_creation_rejected": "OA-REG-001",
    "external.openai.registration_rejected": "OA-REG-000",
    "external.openai.credential_expired": "AUTH-001",
    "external.openai.auth_reauth_required": "AUTH-002",
    "external.openai.auth_route_rejected": "OA-AUTH-000",
    "external.openai.plan_forbidden": "OA-PLAN-403",
    "external.openai.email_change_account_too_new": "OA-EMAIL-002",
    "external.openai.email_change_forbidden": "OA-EMAIL-003",
    "external.openai.email_change_recent_login": "OA-EMAIL-004",
    "external.openai.email_change_rejected": "OA-EMAIL-005",
    "external.openai.email_change_incomplete": "OA-EMAIL-001",
    "external.openai.email_change_failed": "OA-EMAIL-000",
    "external.openai.email_domain_rejected": "OA-EMAIL-006",
    "external.network.mfa_transport": "NET-002",
    "external.network.registration_timeout": "NET-003",
    "external.network": "NET-001",
    "internal.storage": "SYS-DB-001",
    "internal.code": "SYS-CODE-001",
    "internal.browser": "SYS-BROWSER-001",
    "internal.request_prepare": "SYS-REQ-001",
    "sensitive_action_cooldown": "AUTH-PWD-RESET-013",
    "sentinel_rs_binary_unavailable": "SYS-KERNEL-001",
    "sentinel_rs_remote_account_exists": "SYS-KERNEL-005",
    "sentinel_rs_twofa_failed": "SYS-KERNEL-006",
    "sentinel_rs_result_invalid": "SYS-KERNEL-002",
    "sentinel_rs_otp_timeout": "SYS-KERNEL-003",
    "sentinel_rs_registration_failed": "SYS-KERNEL-004",
    "sentinel_rs_email_source_unsupported": "SYS-KERNEL-007",
    "sentinel_rs_protocol_incompatible": "SYS-KERNEL-008",
    "workflow.verification": "FLOW-VERIFY-001",
    "workflow.page_state": "FLOW-PAGE-001",
    "workflow.password_entry_not_hydrated": "FLOW-PWD-001",
    "workflow.password_entry_not_offered": "FLOW-PWD-002",
    "workflow.password_entry_recovery_exhausted": "FLOW-PWD-003",
    "workflow.password_settings_entry_unavailable": "FLOW-PWD-004",
    "workflow.retry_blocked": "FLOW-RETRY-001",
    "workflow.unsupported": "FLOW-UNSUPPORTED-001",
    "unknown.unclassified": "UNK-000",
}

_DISPLAY_SUMMARIES = {
    "browser_unavailable_on_deployment": "当前部署未提供浏览器",
    "configuration.missing": "配置缺失",
    "user.interrupted": "任务已取消",
    "service.interrupted": "服务重启导致任务中断",
    "account.deactivated": "账号已停用",
    "account.email_already_used": "目标邮箱已被使用",
    "account.email_matches_current": "目标邮箱与当前邮箱相同",
    "task.pending": "套餐查询等待执行",
    "external.proxy": "代理获取失败",
    "external.roxy_capacity": "Roxy 窗口额度不足",
    "external.roxy": "Roxy 浏览器服务异常",
    "external.email": "邮箱 / 验证码服务异常",
    "external.email.email_butler_prepare": "邮箱准备失败",
    "external.email.service_unavailable": "邮箱服务暂时不可用",
    "external.email.account_missing": "邮箱服务账号不存在",
    "external.openai": "OpenAI / Codex 服务异常",
    "external.openai.account_creation_rejected": "账号创建被上游拒绝",
    "external.openai.credential_expired": "授权已失效，请刷新 AT",
    "external.openai.auth_reauth_required": "授权已失效，请重新登录",
    "external.openai.auth_route_rejected": "授权路由被拒绝",
    "external.openai.plan_forbidden": "套餐查询接口返回 HTTP 403",
    "external.openai.email_change_account_too_new": "账号注册时间不足，暂不允许换绑",
    "external.openai.email_change_forbidden": "当前会话不允许换绑邮箱",
    "external.openai.email_change_recent_login": "Recent Login 认证失败",
    "external.openai.email_change_rejected": "邮箱换绑请求被拒绝",
    "external.openai.email_change_incomplete": "邮箱换绑未完成",
    "external.openai.email_change_failed": "邮箱换绑失败",
    "external.openai.email_domain_rejected": "目标邮箱域名被拒绝",
    "external.network.mfa_transport": "2FA 通道网络异常",
    "external.network.registration_timeout": "注册认证跳转超时",
    "external.network": "网络 / 上游服务异常",
    "internal.storage": "数据存储异常",
    "internal.code": "本地代码错误",
    "internal.browser": "浏览器自动化异常",
    "internal.request_prepare": "请求在本地准备阶段失败",
    "sensitive_action_cooldown": "重置密码请求处于冷却期，请等待后重试",
    "sentinel_rs_binary_unavailable": "Rust 内核不可用",
    "sentinel_rs_remote_account_exists": "远端已存在该邮箱账号",
    "sentinel_rs_twofa_failed": "Rust 内核 2FA 设置失败",
    "sentinel_rs_result_invalid": "Rust 内核未返回可核验的账号结果",
    "sentinel_rs_otp_timeout": "Rust 内核等待邮箱验证码超时",
    "sentinel_rs_registration_failed": "Rust 内核注册进程失败",
    "sentinel_rs_email_source_unsupported": "Rust 内核不支持当前邮箱来源",
    "sentinel_rs_protocol_incompatible": "Rust 内核注册协议不兼容",
    "workflow.verification": "验证流程失败",
    "workflow.page_state": "页面未进入下一步",
    "workflow.password_entry_not_hydrated": "密码入口页面未加载",
    "workflow.password_entry_not_offered": "当前流程未提供密码入口",
    "workflow.password_entry_recovery_exhausted": "密码入口页面恢复失败",
    "workflow.password_settings_entry_unavailable": "账号设置页没有添加密码入口",
    "workflow.retry_blocked": "原邮箱不可用，不能安全重试",
    "workflow.unsupported": "当前功能不支持",
    "unknown.unclassified": "诊断记录缺少错误细项",
}


def _summary(message: str, limit: int = 160) -> str:
    value = re.sub(r"\s+", " ", str(message or "")).strip()
    value = re.sub(r"^(?:[A-Za-z_][\w.]*Error|Exception):\s*", "", value)
    return value[:limit] + ("…" if len(value) > limit else "")


def _error_projection(
    code: str,
    source: str,
    source_label: str,
    kind_label: str,
    *,
    stage: str,
    error_code: str,
    raw: str,
    summary: str | None = None,
    display_code: str | None = None,
) -> dict[str, Any]:
    resolved_display_code = display_code or _DISPLAY_CODES.get(code, "UNK-000")
    if code == TaskErrorCode.EXTERNAL_OPENAI_AUTH_ROUTE_REJECTED.value:
        status_match = re.search(r"\bHTTP(?:\s+Error)?\s*:?\s*(\d{3})\b", raw, flags=re.IGNORECASE)
        if status_match:
            resolved_display_code = f"OA-AUTH-{status_match.group(1)}"
            summary = f"授权路由被拒绝（HTTP {status_match.group(1)}）"
    result = {
        "code": code,
        "error_code": code,
        "display_code": resolved_display_code,
        "source": source,
        "source_label": source_label,
        "kind_label": kind_label,
        "title": f"{source_label} · {kind_label}",
        "summary": summary or _DISPLAY_SUMMARIES.get(code) or _summary(raw),
        "is_error": code != TaskErrorCode.TASK_PENDING.value,
    }
    result.update(_ERROR_METADATA.get(code, {}))
    supplied_error_code = str(error_code or "").strip()
    result["error_code"] = (
        code if supplied_error_code in _COARSE_PROJECTED_ERROR_CODES else supplied_error_code or code
    )
    result["stage"] = normalize_stage(stage) if stage else "unknown"
    if supplied_error_code:
        result["original_error_code"] = supplied_error_code
    return result


def _cause_error_projection(
    cause: dict[str, str], *, stage: str, error_code: str, raw: str,
) -> dict[str, Any]:
    display_code = cause["cause_display_code"]
    source, source_label = (
        ("user", "用户操作") if display_code.startswith("USR-")
        else ("configuration", "配置错误") if display_code.startswith("CFG-")
        else ("internal", "内部错误") if display_code.startswith("SYS-")
        else ("external", "销售领域") if display_code.startswith("SALES-")
        else ("external", "网络 / 上游服务") if display_code.startswith("NET-")
        else ("external", "邮箱 / 验证码服务") if display_code.startswith("MAIL-")
        else ("workflow", "流程错误") if display_code.startswith("FLOW-") or cause["cause_code"].endswith("_receipt_missing")
        else ("external", "远端服务")
    )
    projection = _error_projection(
        cause["cause_code"], source, source_label, cause["cause_summary"],
        stage=stage, error_code="", raw=raw,
        summary=cause["cause_summary"], display_code=display_code,
    )
    projection.update(cause)
    projection.update({
        "retryability": "conditional", "remote_state_impact": "unknown",
        "next_action": "inspect_failure",
    })
    if cause["cause_code"].startswith("email_derivation_"):
        projection.update(source="internal", source_label="邮箱库存", remote_state_impact="not_started")
        projection["title"] = f"邮箱库存 · {cause['cause_summary']}"
        if cause["cause_code"] == "email_derivation_inventory_empty":
            projection.update(retryability="retryable", next_action="generate_email_inventory")
    if cause["cause_code"] == "local_email_inventory_empty":
        projection.update(source="internal", source_label="邮箱库存", remote_state_impact="not_started")
        projection["title"] = f"邮箱库存 · {cause['cause_summary']}"
    if cause['cause_code'].startswith('email_resource_'):
        projection.update(source='external', source_label='邮箱资源', next_action='inspect_email_resource')
        if cause['cause_code'] in {'email_resource_expired', 'email_resource_expiry_invalid'}:
            projection['retryability'] = 'not_retryable'
    if cause["cause_code"] == "local_config_schema_mismatch":
        projection.update(source="internal", source_label="本地配置", remote_state_impact="unknown",
                          next_action="restart_and_retry")
    if cause["cause_code"] == "sensitive_action_cooldown":
        projection.update(
            retryability="retryable",
            remote_state_impact="unknown",
            next_action="retry_after_cooldown",
        )
    if cause["cause_code"] == "codex_phone_verification_disabled":
        projection.update(remote_state_impact="not_started", next_action="fix_configuration")
    if cause["cause_code"] in _TEAM_CAUSE_DETAILS:
        projection.update(source="workflow", source_label="Team 管理")
        projection["title"] = f"Team 管理 · {cause['cause_summary']}"
        projection["is_error"] = cause["cause_code"] not in _TEAM_NON_ERROR_REASONS
        if cause["cause_code"].startswith("waiting_") or cause["cause_code"] in {"probe_not_ready", "team_account_busy"}:
            projection.update(next_action="wait", remote_state_impact="not_started")
        if cause["cause_code"] in _TEAM_REMOTE_WAIT_REASONS:
            projection["next_action"] = "wait"
        if cause["cause_code"] in _TEAM_RECEIPT_MISSING_CAUSES:
            projection["next_action"] = "retry_with_reconcile"
        if cause["cause_code"] in {
            "team_store_unavailable", "team_outbox_store_failed", "selection_transaction_required",
            "team_auth_context_invalid", "team_execution_failed", "team_workspace_status_check_failed",
        }:
            projection.update(source="internal", source_label="Team 本地执行")
        elif cause["cause_code"] in {"team_auth_network_failed", "team_remote_network_failed",
                                    "team_auth_response_invalid", "team_remote_response_invalid",
                                    "team_auth_required", "team_remote_http_failed"}:
            projection.update(source="external", source_label="Team 远端服务")
        if cause["cause_code"] in {"team_invite_unsupported", "team_accept_unsupported"}:
            projection.update(remote_state_impact="not_started", next_action="retry_when_supported")
    if error_code:
        projection["original_error_code"] = error_code
    return projection
