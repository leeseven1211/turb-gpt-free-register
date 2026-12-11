"""历史错误原文的分类入口及注册 HTTP 兼容处理。"""
from __future__ import annotations

import re
from typing import Any

from .account_setup import _email_change_error_projection
from .codes import TaskErrorCode
from .projection import _error_projection
from .raw_rules import _RULES

_SOURCE_LABELS = {
    "configuration": "配置错误",
    "user": "用户操作",
    "external": "外部错误",
    "internal": "内部错误",
    "workflow": "流程错误",
    "unknown": "诊断证据不足",
    "system": "系统事件",
}


def _registration_error_projection(
    raw: str,
    *,
    haystack: str,
    stage: str,
    task_type: str,
    error_code: str,
) -> dict[str, Any] | None:
    if str(task_type or "").strip().lower() not in {"registration", "registration_resume"}:
        return None
    if "http error" not in haystack and "registration_failed" not in haystack:
        return None
    status_match = re.search(r"(?:HTTP\s+Error|HTTP)\s*:?[\s(]*(\d{3})", raw, flags=re.IGNORECASE)
    if not status_match:
        return None
    status = status_match.group(1)
    return _error_projection(
        TaskErrorCode.EXTERNAL_OPENAI_REGISTRATION_REJECTED.value,
        "external",
        "OpenAI / ChatGPT",
        "注册请求被拒绝",
        stage=stage,
        error_code=error_code,
        raw=raw,
        summary=f"注册请求被拒绝（HTTP {status}）",
        display_code=f"OA-REG-{status}",
    )


def _classify_raw_task_error(
    message: Any,
    *,
    stage: str = "",
    task_type: str = "",
    error_code: str = "",
) -> dict[str, Any] | None:
    """把原始错误投影成前端可读的稳定分类；空错误返回 ``None``。"""
    raw = str(message or "").strip()
    if not raw:
        return None
    if raw in {"net::ERR_HTTP2_PING_FAILED", "ERR_HTTP2_PING_FAILED"}:
        return _error_projection(
            "browser_http2_ping_failed", "external", "网络传输", "HTTP/2连接保活失败",
            stage=stage, error_code=error_code, raw=raw,
            summary="HTTP/2连接保活失败", display_code="NET-HTTP2-001",
        )
    if str(task_type or "").strip().lower() == "plan_check" and raw.upper() == "HTTP 403":
        return _error_projection(
            TaskErrorCode.EXTERNAL_OPENAI_PLAN_FORBIDDEN.value,
            "external", "OpenAI / ChatGPT", "套餐查询接口被拒绝",
            stage=stage, error_code=error_code, raw=raw,
        )
    if str(task_type or "").strip().lower() == "email_change" and raw in {
        "邮箱准备失败: begin 请求本地准备失败",
        "邮箱换绑失败: begin 请求本地准备失败",
    }:
        return _error_projection(
            TaskErrorCode.INTERNAL_REQUEST_PREPARE.value,
            "internal", "本地流程", "请求准备失败",
            stage=stage, error_code=error_code, raw=raw,
            summary="邮箱换绑 begin 请求在本地准备阶段失败",
        )
    # 只匹配实际错误；Codex 等阶段名只定位发生位置，不能证明上游服务失败。
    haystack = raw.lower()
    if "remail 库存不足" in haystack:
        return _error_projection(
            TaskErrorCode.EXTERNAL_EMAIL.value,
            "external", "邮箱服务", "库存不足",
            stage=stage, error_code=error_code, raw=raw,
            summary="库存不足",
        )
    if str(task_type or "").strip().lower() == "email_change":
        projection = _email_change_error_projection(
            raw,
            haystack,
            stage=stage,
            error_code=error_code,
        )
        if projection is not None:
            return projection
    registration_projection = _registration_error_projection(
        raw,
        haystack=haystack,
        stage=stage,
        task_type=task_type,
        error_code=error_code,
    )
    if registration_projection is not None:
        return registration_projection
    for code, source, source_label, kind_label, needles in _RULES:
        if any(needle in haystack for needle in needles):
            summary = None
            if code == "external.proxy" and "proxypooltimeout" in haystack:
                summary = (
                    "IP 查询次数已用尽，等待换线超时"
                    if "查询次数上限" in raw else "等待可用线路超时"
                )
            return _error_projection(
                code,
                source,
                source_label,
                kind_label,
                stage=stage,
                error_code=error_code,
                raw=raw,
                summary=summary,
            )
    return _error_projection(
        TaskErrorCode.UNKNOWN.value,
        "unknown",
        _SOURCE_LABELS["unknown"],
        "错误诊断记录缺失",
        stage=stage,
        error_code=error_code,
        raw=raw,
    )
