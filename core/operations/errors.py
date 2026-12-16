"""任务错误的统一展示分类。

这里只做稳定、无副作用的展示投影，不改写原始错误和数据库记录。注册任务、Codex/2FA
补跑及账号操作任务都可复用同一套分类口径；完整技术信息仍保留在日志中。
"""
from __future__ import annotations

from typing import Any

from core.operations.error_classification.account_setup import _password_recovery_error_projection
from core.operations.error_classification.codes import (
    ErrorCode,
    TaskErrorCode,
    is_request_unknown,
    stable_error_code,
)
from core.operations.error_classification.concurrency import _concurrency_error_projection
from core.operations.error_classification.fallback import (
    _failure_diagnostics_missing_cause,
    _failure_stage,
    _receipt_missing_cause,
)
from core.operations.error_classification.historical_causes import (
    _sentinel_rs_error_cause as _sentinel_rs_error_cause,
)
from core.operations.error_classification.integrations import (
    _C2A_ERROR_DETAILS as _C2A_ERROR_DETAILS,
)
from core.operations.error_classification.integrations import (
    _SUB2API_ERROR_DETAILS as _SUB2API_ERROR_DETAILS,
)
from core.operations.error_classification.integrations import (
    _c2a_error_projection,
    _sub2api_error_projection,
)
from core.operations.error_classification.mailbox import _BUTLER_RECIPIENT_CAUSES as _BUTLER_RECIPIENT_CAUSES
from core.operations.error_classification.projection import _cause_error_projection, _error_projection
from core.operations.error_classification.raw import _classify_raw_task_error
from core.operations.error_classification.registration import (
    _DEVICE_REPLAY_CAUSE_DETAILS as _DEVICE_REPLAY_CAUSE_DETAILS,
)
from core.operations.error_classification.registration import (
    REGISTRATION_REQUEST_UNKNOWN_CAUSE_CODES,
    registration_diagnostic_cause_code,
    safe_registration_diagnostics,
)
from core.operations.error_classification.resolution import _resolve_error_cause
from core.operations.error_classification.sales import _SALES_CONTEXT_ERROR_DETAILS, SALES_ERROR_DETAILS
from core.operations.error_classification.structured_causes import _specific_error_cause
from core.operations.error_classification.team import (
    _TEAM_CAUSE_DETAILS,
    _TEAM_RECEIPT_MISSING_CAUSES,
    _TEAM_STAGES,
)
from core.operations.stages import normalize_stage


def _plan_failure_projection(
    raw: str, summary: dict, *, stage: str, task_status: str, previous: dict | None,
) -> dict | None:
    """只细化套餐诊断，不改变已有重跑和远端回执语义。"""
    from core.accounts.plans.errors import classify_plan_failure, country_failures_from_summary, summarize_plan_failures

    refresh = summary.get("auto_refresh_at")
    if isinstance(refresh, dict) and refresh.get("attempted") is True and refresh.get("ok") is False:
        refresh_error = str(refresh.get("error") or "AT 自动刷新未完成")
        info = classify_task_error(
            refresh_error, task_type="token_refresh", stage=str(refresh.get("failure_stage") or "reauth"),
            error_code=str(refresh.get("cause_code") or refresh.get("error_code") or ""),
            result_summary=refresh, task_status=task_status,
        )
        if info is not None:
            info = dict(info)
            info["summary"] = "自动刷新 AT 失败：" + str(info.get("summary") or "诊断记录不完整")
            info["title"] = "自动刷新 AT · " + str(info.get("kind_label") or "认证失败")
            info["auto_refresh_at_failed"] = True
            # 刷新过程已有的恢复提示由外层当前任务结果决定，不从内联投影扩张约束。
            for key in ("retryability", "remote_state_impact", "next_action"):
                info.pop(key, None)
                if key in (previous or {}):
                    info[key] = previous[key]
            return info
    failures = country_failures_from_summary(summary)
    if failures:
        codes = {row["code"] for row in failures}
        code = next(iter(codes)) if len(codes) == 1 else "plan_country_mixed_failures"
        message = summarize_plan_failures(failures)
    elif raw.startswith("全部国家查询失败"):
        return previous
    else:
        if stage == "network" and (previous or {}).get("code") not in {None, TaskErrorCode.UNKNOWN.value}:
            return previous
        failure = classify_plan_failure({**summary, "error": raw}, local_check_observed=True)
        if failure["code"] == "detail_incomplete":
            return previous
        code, message = failure["code"], failure["summary"]
    display = {
        "token_http_401": "OA-PLAN-401", "token_local_expired": "AUTH-PLAN-EXP",
        "token_missing": "AUTH-PLAN-MISSING", "token_expired_or_rejected": "AUTH-PLAN-EVIDENCE",
        "plan_http_forbidden": "OA-PLAN-403", "plan_http_rate_limited": "OA-PLAN-429",
        "detail_incomplete": "OA-PLAN-EVIDENCE", "plan_country_mixed_failures": "OA-PLAN-MIXED",
    }.get(code, "NET-PLAN-" + code.upper().replace("_", "-"))
    info = _error_projection(
        code, "external", "套餐查询", message, stage="plan_check", error_code="", raw=raw,
        summary=message, display_code=display,
    )
    for key in ("retryability", "remote_state_impact", "next_action"):
        if key in (previous or {}):
            info[key] = previous[key]
    info.update(cause_code=code, cause_display_code=display, cause_summary=message)
    return info


def classify_task_error(
    message: Any,
    *,
    stage: str = "",
    task_type: str = "",
    error_code: str = "",
    result_summary: dict[str, Any] | None = None,
    task_status: str = "",
    cancel_reason: str = "",
) -> dict[str, Any] | None:
    """具体原因优先展示；回执缺失只约束后续操作，不充当通用主错误。"""
    raw = str(message or "").strip()
    summary_data = result_summary if isinstance(result_summary, dict) else {}
    saved_team_stage = normalize_stage(summary_data.get("failure_stage") or stage)
    stage = _failure_stage(stage, summary_data)
    if str(task_type or "").startswith("team_") and saved_team_stage in _TEAM_STAGES:
        # Team 阶段描述实际执行位置，不用认证子请求阶段覆盖成员认证等业务阶段。
        stage = saved_team_stage
    task_status_key = str(task_status or "").strip().lower()
    concurrency_projection = _concurrency_error_projection(raw, error_code, summary_data, stage)
    if concurrency_projection is not None:
        return concurrency_projection
    reconcile_required = (
        task_status_key == "request_unknown"
        or str(error_code or "").strip().lower() == "request_unknown"
        or is_request_unknown(summary_data)
        or any(marker in raw.lower() for marker in (
            "request_unknown", "password_result_unknown", "远端请求结果待确认", "需人工对账",
            "结果待确认", "结果未知", "远端写请求尚未完成整条任务核验", "远端账号状态待核验",
            "禁止直接重试", "远端结果待确认", "结果待核验",
        ))
    )
    if task_status_key in {"cancelled", "canceled"} and (
        summary_data.get("cancelled") is True
        or summary_data.get("cancel_requested") is True
        or str(error_code or "").lower() == TaskErrorCode.USER_INTERRUPTED.value
        or str(cancel_reason or "").startswith(("用户手动停止", "批量任务请求停止", "批量任务取消未开始"))
    ):
        projection = _error_projection(
            TaskErrorCode.USER_INTERRUPTED.value,
            "user",
            "用户操作",
            "任务被停止",
            stage=stage,
            error_code=error_code,
            raw=raw,
            summary="任务已取消",
            display_code="USR-001",
        )
        if reconcile_required:
            projection.update(reconcile_required=True, retryability="manual_only",
                              remote_state_impact="unknown", next_action="manual_reconcile")
        return projection
    sub2api_projection = _sub2api_error_projection(raw, error_code=error_code, stage=stage, summary=summary_data)
    if sub2api_projection is not None:
        if reconcile_required:
            sub2api_projection.update(reconcile_required=True, retryability="manual_only",
                                     remote_state_impact="unknown", next_action="manual_reconcile")
        return sub2api_projection
    c2a_projection = _c2a_error_projection(raw, error_code=error_code, stage=stage, summary=summary_data)
    if c2a_projection is not None:
        if reconcile_required:
            c2a_projection.update(reconcile_required=True, retryability="manual_only",
                                  remote_state_impact="unknown", next_action="manual_reconcile")
        return c2a_projection
    recovery_projection = _password_recovery_error_projection(
        raw, stage=stage, error_code=error_code, summary=summary_data,
    )
    if recovery_projection is not None:
        # 本次只补主原因展示；沿用旧原文分类的恢复提示，避免细分类改变重跑资格。
        previous = _classify_raw_task_error(raw, stage=stage, task_type=task_type, error_code=error_code) or {}
        for name in ('retryability', 'remote_state_impact', 'next_action'):
            recovery_projection.pop(name, None)
            if name in previous:
                recovery_projection[name] = previous[name]
        if reconcile_required:
            recovery_projection.update({
                'reconcile_required': True, 'retryability': 'manual_only',
                'remote_state_impact': 'unknown', 'next_action': 'manual_reconcile',
            })
        return recovery_projection
    cause, stage = _resolve_error_cause(
        raw, task_type=task_type, task_status=task_status, stage=stage,
        error_code=error_code, summary_data=summary_data,
    )
    raw_projection = None
    if cause is not None and cause["cause_code"] in _TEAM_CAUSE_DETAILS:
        # Team 摘要只描述业务阶段，已保存的密码、验证码、网络或存储细因仍优先。
        explicit_code = str(error_code or "").strip()
        if explicit_code and explicit_code not in _TEAM_CAUSE_DETAILS:
            explicit_cause = _specific_error_cause({**summary_data, "cause_code": explicit_code})
            if explicit_cause is not None:
                cause = explicit_cause
        if cause["cause_code"] in _TEAM_CAUSE_DETAILS:
            raw_projection = _classify_raw_task_error(raw, stage=stage, task_type=task_type, error_code=error_code)
            raw_override_codes = {
                TaskErrorCode.INTERNAL_STORAGE.value, TaskErrorCode.EXTERNAL_NETWORK.value,
                TaskErrorCode.EXTERNAL_NETWORK_MFA_TRANSPORT.value, TaskErrorCode.EXTERNAL_PROXY.value,
            }
            if cause["cause_code"] in {"team_auth_network_failed", "team_remote_network_failed"}:
                # “团队认证网络失败”自身会命中通用网络文案；保留已记录的请求范围。
                raw_override_codes.discard(TaskErrorCode.EXTERNAL_NETWORK.value)
            if raw_projection is not None and raw_projection["code"] in raw_override_codes:
                cause = None
    if cause is not None and cause["cause_code"] in {
        "refresh_driver_exception", "protocol_auth_unknown_error", "protocol_v2_unknown_error", "protocol_v3_unknown_error",
        "protocol_rust_unknown_error", "post_register_failure",
    }:
        raw_projection = _classify_raw_task_error(raw, stage=stage, task_type=task_type, error_code=error_code)
        # 驱动兜底异常只定位失败范围；明确的代理、数据库等原始错误仍应作为主原因。
        if raw_projection is not None and raw_projection["code"] != TaskErrorCode.UNKNOWN.value:
            cause = None
    if cause is not None:
        projection = _cause_error_projection(cause, stage=stage, error_code=error_code, raw=raw)
    else:
        projection = raw_projection or _classify_raw_task_error(raw, stage=stage, task_type=task_type, error_code=error_code)
        if (projection is None or projection["code"] == TaskErrorCode.UNKNOWN.value) and (
            raw or error_code or reconcile_required or str(task_status or "").strip().lower() in {
                "failed", "attention_required", "request_unknown", "partial_success", "deactivated",
            }
        ):
            cause = (_receipt_missing_cause(stage=stage, task_type=task_type, summary=summary_data)
                     if reconcile_required else _failure_diagnostics_missing_cause(stage=stage, task_type=task_type))
            previous = projection
            projection = _cause_error_projection(cause, stage=stage, error_code=error_code, raw=raw)
            for name in ("retryability", "remote_state_impact", "next_action"):
                if name in (previous or {}):
                    projection[name] = previous[name]
    if str(task_type or "").strip().lower() == "plan_check":
        projection = _plan_failure_projection(
            raw, summary_data, stage=stage, task_status=task_status, previous=projection,
        )
    if (
        projection is not None
        and projection.get("cause_code") == "sensitive_action_cooldown"
        and summary_data.get("remote_receipt_state") in ("not_submitted", "rejected")
    ):
        projection["remote_state_impact"] = "remote_unchanged"
    if projection is not None and reconcile_required:
        # 保留防重复执行的恢复语义，但主错误仍是已证实的具体失败原因。
        projection.update({
            "reconcile_required": True, "retryability": "manual_only",
            "remote_state_impact": "unknown", "next_action": "manual_reconcile",
        })
        if projection["code"] in _TEAM_RECEIPT_MISSING_CAUSES:
            # 回执未知需要重跑前核对，不永久阻断 Team 批量任务的人工重跑。
            projection.update(retryability="conditional", next_action="retry_with_reconcile")
    sales_task_key = str(task_type or "").strip().lower()
    stored_sales_code = str(summary_data.get("cause_code") or "").strip()
    if (
        sales_task_key in {"sales_sync", "sales_listing"}
        and stored_sales_code
        and stored_sales_code == str(error_code or "").strip()
        and stored_sales_code not in SALES_ERROR_DETAILS
        and stored_sales_code not in _SALES_CONTEXT_ERROR_DETAILS
        and projection is not None
    ):
        # 未登记销售码只保留原始证据，不能被诊断兜底码替换或猜成具体销售原因。
        projection["error_code"] = stored_sales_code
        projection["original_error_code"] = stored_sales_code
    return projection


__all__ = [
    "ErrorCode",
    "REGISTRATION_REQUEST_UNKNOWN_CAUSE_CODES",
    "SALES_ERROR_DETAILS",
    "TaskErrorCode",
    "classify_task_error",
    "is_request_unknown",
    "stable_error_code",
    "safe_registration_diagnostics",
    "registration_diagnostic_cause_code",
]
