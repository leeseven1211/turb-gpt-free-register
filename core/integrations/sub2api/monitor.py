# -*- coding: utf-8 -*-
"""Sub2API 异常账号巡检；只编排现有刷新、OAuth 和定向同步入口。"""
from __future__ import annotations

import importlib
import json
import logging
import re
import time
import uuid
from collections import Counter
from contextvars import ContextVar
from typing import Any

from config import email as email_config
from config import sub2api as _cfg
from core import db
from core.accounts.credentials import get_account_login_credentials
from core.codex import operation_service, token_refresh_service
from core.integrations.sub2api import client, jobs
from core.runtime import scheduler_state
from core.runtime.periodic import PeriodicThread
from core.storage import sub2api as repair_store
from core.storage.operations import runtime as operation_runtime_store
from core.operations import task_gateway
from core.operations.diagnostics.adapters import codex as diagnostics
from core.operations.phase_reporting import report_phase
from core.integrations.sub2api import monitor_collections, monitor_ownership
from core.storage.sub2api_repair_ownership import source_credential
from core.storage import sub2api_monitor as collection_store

logger = logging.getLogger(__name__)
_TASK = "sub2api_monitor"
_SCHEDULER = PeriodicThread("sub2api-monitor")
_ACTIVE = {"queued", "running", "cancelling", "settling", "waiting", "retrying", "stopping"}
_SUCCESS = {"success", "succeeded", "completed"}
_CHILD_FAILURE_STATUSES = {"failed", "attention_required", "request_unknown", "deactivated", "interrupted",
                           "unsupported", "cancelled", "canceled", "stopped", "terminated"}
_WAIT_STAGES = {"refresh_wait", "reauth_wait", "refresh_submitting", "reauth_submitting"}
_CONTINUATION_STAGES = _WAIT_STAGES | {"sync_wait"}
_SCAN = ContextVar("sub2api_monitor_scan", default=None)
_PHASE_REPORT = ContextVar("sub2api_monitor_phase_report", default=None)


def _now() -> float:
    return time.time()


def _enabled() -> bool:
    return bool(getattr(_cfg, "SUB2API_MONITOR_ENABLED", False))


def _periodic_enabled() -> bool:
    """新异常发现只遵守自动巡检开关。"""
    return _enabled()


def _continuation_repairs(backend: str) -> list[dict]:
    enabled = _enabled()
    return [row for row in repair_store.list_repairs(backend, active_only=True)
            if row.get("stage") in _CONTINUATION_STAGES and (enabled or row.get("manual_requested"))]


def _periodic_interval() -> int:
    return _interval()


def _interval() -> int:
    return max(1, int(getattr(_cfg, "SUB2API_MONITOR_INTERVAL_SECONDS", 300) or 300))


def _cooldown() -> int:
    return max(1, int(getattr(_cfg, "SUB2API_MONITOR_COOLDOWN_SECONDS", 300) or 300))


def _object(value: Any) -> dict:
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            return parsed if isinstance(parsed, dict) else {}
        except (ValueError, TypeError):
            pass
    return {}


def _remote_email(row: dict) -> str:
    for value in (_object(row.get("credentials")).get("email"), _object(row.get("extra")).get("email"), row.get("email"), row.get("name")):
        address = str(value or "").strip().lower()
        if address.startswith("oauth---"):
            address = address[len("oauth---"):]
        if re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", address):
            return address
    return ""


def _remote_error(row: dict) -> str:
    """分类只用于选择修复动作，绝不据 401 推断账号停用。"""
    text = " ".join(str(row.get(key) or "") for key in ("error_message", "error", "error_code", "http_status", "last_error")).lower()
    if re.search(r"account[_ -]deactivated|account[_ -]disabled|user[_ -]deactivated", text):
        return "remote_account_deactivated"
    if re.search(r"\b(?:429|5\d\d)\b|rate.?limit|too many requests|timeout|timed out|connection|network", text):
        return "remote_transient_error"
    if re.search(r"\b401\b|unauthori[sz]ed|invalid_grant|invalid[_ -](?:access[_ -])?token|token.+(?:expired|revoked|invalidated)|(?:expired|revoked).+token", text):
        return "remote_oauth_error"
    return "unrecognized_remote_error"


def register_actions() -> None:
    task_gateway.register_operation_actions(
        "sub2api_scan",
        retry_handler=task_gateway.default_operation_retry,
        cancel_handler=task_gateway.default_operation_cancel,
        terminate_handler=task_gateway.default_operation_terminate,
    )


def register_handler() -> None:
    """启动时恢复已排队扫描，注册本身不读取远端。"""
    task_gateway.register_operation_handler("sub2api_scan", _handle_scan, config_allowlist=())


def _handle_scan(context):
    context.checkpoint()
    report = getattr(context, "report", None)
    data = context.run.get("data") or {}
    report_phase(report, stage="preflight", state="running", message="正在核验 Sub2API 巡检配置")
    if callable(report):
        report(stage="preflight", state="success", message="Sub2API 巡检配置预检通过")
        report(stage="sub2api_scan", state="running", message="正在扫描 Sub2API 异常账号与修复状态")
    observer = diagnostics.ScanObservation("sub2api")
    diagnostic_scope = diagnostics.current_scan.set(observer)
    phase_scope = _PHASE_REPORT.set(report)
    try:
        result = _run_once(force=bool(data.get("force")), continuation_only=bool(data.get("continuation_only")))
    finally:
        _PHASE_REPORT.reset(phase_scope)
        diagnostics.current_scan.reset(diagnostic_scope)
    reasons = result.get("reasons") or {}
    failure = next((code for code in (
        "backend_not_configured", "local_state_unavailable", "remote_scan_failed",
    ) if reasons.get(code)), None)
    if failure:
        if callable(report):
            report(stage="sub2api_scan", state="failed", message="Sub2API 异常扫描未完成")
        return task_gateway.OperationResult.failed(
            "Sub2API 异常扫描未完成", result,
            diagnostic=observer.finish(result, failed=True, failure_code=result.get("error_code") or failure,
                                       stage=result.get("stage", "sub2api_scan")),
        )
    message = "Sub2API 待续修复已推进" if result.get("continuation_only") else "Sub2API 异常扫描完成，修复任务分别入队"
    if callable(report):
        report(stage="sub2api_scan", state="success", message="Sub2API 异常账号扫描完成")
    return task_gateway.OperationResult.success(
        result, message=message, diagnostic=observer.finish(result, stage="sub2api_repair"),
    )


def run_once(*, force: bool = False, continuation_only: bool = False) -> dict:
    """手动与定时扫描统一持久入队，子任务等待不占用扫描许可。"""
    register_handler()
    result = task_gateway.submit_durable_operation(
        task_type="sub2api_scan", account_id=None, email="",
        trigger="manual" if force else "scheduled_continuation" if continuation_only else "scheduled",
        source_id=f"sub2api-scan:{uuid.uuid4().hex}", data={"force": bool(force), "continuation_only": bool(continuation_only)},
        resource_family="sub2api_scan",
    )
    return {"ok": bool(result.get("accepted")), **result}


def status() -> dict:
    """可公开的安全状态；修复记录只聚合阶段数，不返回账号信息。"""
    states: dict[str, int] = {}
    try:
        backend = client.configured_backend_identity()
        if backend:
            states = dict(Counter(str(item.get("stage") or "idle") for item in repair_store.list_repairs(backend, active_only=True)))
    except Exception:
        pass
    return {**scheduler_status(),
            "group_ids": client.configured_monitor_group_ids(),
            "interval_seconds": _interval(), "cooldown_seconds": _cooldown(),
            "max_per_cycle": max(1, int(getattr(_cfg, "SUB2API_MONITOR_MAX_PER_CYCLE", 20) or 20)),
            "repair_stages": states, **scheduler_state.describe(_TASK, _interval())}


def _scheduler_loop() -> None:
    scheduler_state.run_periodic(
        task=_TASK, label="Sub2API 异常巡检", work=run_once,
        enabled=_periodic_enabled, interval_seconds=_periodic_interval,
        stop=_SCHEDULER.stop_event, lifecycle=_SCHEDULER,
    )


def start_periodic_monitor() -> bool:
    """启动一个可观测的周期巡检，保留运行时准入边界。"""
    try:
        started = _SCHEDULER.start(_scheduler_loop, before_start=register_handler)
    except Exception:
        logger.exception("周期巡检启动失败，可稍后重试")
        return False

    return started


def stop_periodic_monitor(timeout: float = 2.0) -> bool:
    return _SCHEDULER.stop(timeout)


def scheduler_status() -> dict:
    return _SCHEDULER.status(enabled=_enabled())

from .monitor_repairs import (
    _automatic_login_ready as _automatic_login_ready,
    _save as _save,
    _reason as _reason,
    _cool as _cool,
    _queue_sync as _queue_sync,
    _start_reauth as _start_reauth,
    _run_failure_code as _run_failure_code,
    _stop_repair as _stop_repair,
    _process as _process,
)

from .monitor_scan import (
    _run_once as _run_once,
)
