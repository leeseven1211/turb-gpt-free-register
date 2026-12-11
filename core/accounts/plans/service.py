# -*- coding: utf-8 -*-
"""套餐、Go / Plus 优惠查询后台队列。"""
from __future__ import annotations

import logging
import os as os
import random as random
import sys
import threading
import time as time
import uuid as uuid
from datetime import datetime as datetime

from config import proxy as proxy_cfg  # noqa: F401
from config.schema import get_config_snapshot as get_config_snapshot
from core.operations.diagnostics.adapters import accounts_health
from core.operations.runtime import OperationCancelled as OperationCancelled
from core.operations import run_log as task_run_log  # noqa: F401
from core.operations import task_gateway as account_task_store
from core.storage import accounts as db
from core.accounts.plans import (
    country_execution, execution, handlers, query_execution, query_policy, registration_execution,
    reporting, result_presentation,
    result_summary, settings,
)
from core.accounts.plans import submission as _submission
from core.accounts.plans.client import check_account_plan as check_account_plan
from core.accounts.plans.promotion import (
    normalize_duration_num_periods as normalize_duration_num_periods,
    normalize_duration_period as normalize_duration_period,
    primary_plan_promotion as primary_plan_promotion,
    promotion_label as promotion_label,
    sanitize_promotion_text as sanitize_promotion_text,
)
from core.accounts.plans.result_summary import _checkout_summary as _checkout_summary
from core.operations.reporter import TaskReporter
from core.operations.executor import configured_workers, operation_log_context
from core.operations.executor import executor as _ACCOUNT_EXECUTOR
from core.accounts.liveness.service import LIVE_CONFIG_ALLOWLIST

logger = logging.getLogger('core.plan_check_service')
submission = _submission
# 拆出的步骤沿用套餐查询原入口的可替换绑定。
_REPORTING_OWNER = sys.modules[__name__]


def _int_setting(name: str, default: int, lower: int, upper: int) -> int:
    return query_policy._int_setting(_REPORTING_OWNER, name, default, lower, upper)


def _float_setting(name: str, default: float, lower: float, upper: float) -> float:
    return query_policy._float_setting(_REPORTING_OWNER, name, default, lower, upper)


_WORKERS = _int_setting("PLAN_CHECK_WORKERS", 3, 1, 16)
_QUEUE_LIMIT = _int_setting("PLAN_CHECK_QUEUE_LIMIT", 500, _WORKERS, 5000)
_QUEUE_SLOTS = threading.BoundedSemaphore(_QUEUE_LIMIT)  # synchronous compatibility only
_RATE_LOCK = threading.Lock()
_NEXT_REQUEST_AT = 0.0


class _RegistrationExecutorCompatibility:
    """Keep the old registration-pool patch surface without a local worker."""

    def submit(self, *_args, **_kwargs):
        raise RuntimeError(
            "plan_check native operations must be submitted through task_gateway"
        )


# Older callers/tests patch this symbol to observe the registration boundary.
# Native standalone plan checks never call it; the durable gateway owns claim
# and dispatch, while ``_ACCOUNT_EXECUTOR`` preserves the common-pool identity
# expected by the remaining account-operation compatibility surface.
_EXECUTOR = _RegistrationExecutorCompatibility()

PLAN_CONFIG_ALLOWLIST = settings.build_plan_config_allowlist(LIVE_CONFIG_ALLOWLIST)
_snapshot_value = settings._snapshot_value


def _payment_methods_enabled(config_snapshot: dict | None = None) -> bool:
    return query_policy._payment_methods_enabled(_REPORTING_OWNER, config_snapshot)


def _captured_proxy_source(purpose: str) -> str | None:
    """Resolve the effective route once, without persisting its URL/secret."""
    return settings._captured_proxy_source(_REPORTING_OWNER, purpose)


class _ReporterAdapter(reporting.ReporterAdapter):
    def __init__(self, task_id: int | None, context=None, *, finish_operation: bool = True,
                 diagnostic_result: dict | None = None):
        super().__init__(
            _REPORTING_OWNER, task_id, context,
            finish_operation=finish_operation, diagnostic_result=diagnostic_result,
        )


def _checkpoint(context, message: str = "用户手动停止套餐查询") -> None:
    if context is not None:
        context.checkpoint(message)


def _wait_for_rate_slot(config_snapshot: dict | None = None, *, deadline_at: float | None = None,
                        operation_context=None) -> None:
    return query_policy._wait_for_rate_slot(
        _REPORTING_OWNER, config_snapshot, deadline_at=deadline_at, operation_context=operation_context,
    )


def _registration_recheck_delay(config_snapshot: dict | None = None) -> float:
    return query_policy._registration_recheck_delay(_REPORTING_OWNER, config_snapshot)


def _query_account_plan(
    *,
    email: str,
    access_token: str,
    trigger: str,
    proxy: str | None,
    timezone_offset_min: str,
    session=None,
    config_snapshot: dict | None = None,
    include_checkout: bool = False,
    checkout_country: str | None = None,
    checkout_checkpoint=None,
) -> dict:
    return query_execution._query_account_plan(
        _REPORTING_OWNER, email=email, access_token=access_token, trigger=trigger, proxy=proxy,
        timezone_offset_min=timezone_offset_min, session=session, config_snapshot=config_snapshot,
        include_checkout=include_checkout, checkout_country=checkout_country,
        checkout_checkpoint=checkout_checkpoint,
    )


def _plan_query_record(result: dict, *, phase: str) -> dict:
    """逐次保存已脱敏活动信息，首次响应不会被注册复查覆盖。"""
    return reporting._plan_query_record(_REPORTING_OWNER, result, phase=phase)


def _record_promotion_queries(reporter, result: dict) -> None:
    """每次响应单独写入任务事件，证据保持扁平以兼容日志深度限制。"""
    return reporting._record_promotion_queries(_REPORTING_OWNER, reporter, result)


def _plan_promotion_log_summary(result: dict) -> str:
    """只概述本次响应，缺少套餐记录时不能推断为无优惠。"""
    return result_presentation._plan_promotion_log_summary(_REPORTING_OWNER, result)


def _checkout_message(result: dict) -> str:
    return result_summary._checkout_message(_REPORTING_OWNER, result)


def _plan_result_summary(result: dict) -> dict:
    """把套餐结果和活动证据写入每次任务，避免账号快照更新后丢失历史。"""
    return result_summary._plan_result_summary(_REPORTING_OWNER, result)


def _observe_plan_writeback(save, *, result: dict, diagnostic: dict):
    """记录已有写回的返回值或异常，沿用调用方的处理分支。"""
    try:
        saved = save()
    except Exception as exc:
        diagnostic.update(result=result, exception=exc)
        raise
    if saved is False:
        diagnostic.update(result=result, exception=None)
    return saved


def _plan_check_session(route, account_id: int, email: str):
    return query_execution._plan_check_session(_REPORTING_OWNER, route, account_id, email)


def _run_country_plan_checks(
    *, account_id: int, email: str, access_token: str, trigger: str, proxy: str | None,
    timezone_offset_min: str, countries: list[str], reporter, operation_context,
    config_snapshot: dict | None, proxy_source: str | None, fence: dict | None = None,
    at_recovery=None, writeback_diagnostic: dict | None = None,
) -> dict:
    """逐国查询并立即保存结果，单国缺货或请求失败不会跳过后续国家。"""
    return country_execution.run_country_plan_checks(
        _REPORTING_OWNER,
        account_id=account_id, email=email, access_token=access_token, trigger=trigger, proxy=proxy,
        timezone_offset_min=timezone_offset_min, countries=countries, reporter=reporter,
        operation_context=operation_context, config_snapshot=config_snapshot, proxy_source=proxy_source,
        fence=fence, at_recovery=at_recovery, writeback_diagnostic=writeback_diagnostic,
    )


def _interrupted_country_result(account_id: int, error_result: dict, *, fence: dict | None) -> dict:
    from core.storage.accounts.plan_countries import finish_unfinished_countries
    from core.accounts.plans.countries import aggregate_country_results
    rows = finish_unfinished_countries(account_id, status=error_result.get("status") or "failed", error=error_result["error"], fence=fence)
    result = aggregate_country_results(rows)
    result.update(error_result)
    result["promotion_query_history"] = [
        {"phase": "initial", "country": row["country"], "ok": row.get("status") == "success",
         "http_status": row.get("http_status"), "checked_at": row.get("checked_at")}
        for row in rows
    ]
    return result


def _log_plan_result(email: str, trigger: str, result: dict) -> None:
    if result.get("ok"):
        logger.info(
            "[Plan] 后台查询成功: %s, plan=%s, %s, trigger=%s",
            email,
            result.get("current_plan_type") or "unknown",
            _plan_promotion_log_summary(result),
            trigger,
        )
    else:
        logger.warning(
            "[Plan] 后台查询失败: %s, trigger=%s, error=%s",
            email,
            trigger,
            result.get("error") or "未知错误",
        )


def _run_plan_check(
    *,
    account_id: int,
    email: str,
    access_token: str,
    trigger: str,
    proxy: str | None,
    timezone_offset_min: str,
    task_id: int | None = None,
    operation_context=None,
    release_queue_slot: bool = False,
    config_snapshot: dict | None = None,
    proxy_source: str | None = None,
    countries: list[str] | None = None,
    finish_operation: bool = True,
    diagnostic_result: dict | None = None,
    at_recovery=None,
) -> dict:
    return execution.run_plan_check(
        _REPORTING_OWNER,
        account_id=account_id, email=email, access_token=access_token, trigger=trigger, proxy=proxy,
        timezone_offset_min=timezone_offset_min, task_id=task_id, operation_context=operation_context,
        release_queue_slot=release_queue_slot, config_snapshot=config_snapshot, proxy_source=proxy_source,
        countries=countries, finish_operation=finish_operation, diagnostic_result=diagnostic_result,
        at_recovery=at_recovery,
    )


def check_registration_account_plan(
    *,
    account_id: int,
    email: str,
    access_token: str,
    proxy: str,
    session=None,
    timezone_offset_min: str = "-",
    trigger: str = "registration_auto",
    config_snapshot: dict | None = None,
) -> dict:
    """用注册任务的同一代理同步查询套餐，返回后调用方才可释放代理租约。"""
    return registration_execution.check_registration_account_plan(
        _REPORTING_OWNER,
        account_id=account_id, email=email, access_token=access_token, proxy=proxy,
        session=session, timezone_offset_min=timezone_offset_min, trigger=trigger, config_snapshot=config_snapshot,
    )


_numeric_batch_id = _submission._numeric_batch_id
_native_response = _submission._native_response


def _cancel_unclaimed_native_run(run_id: int | None) -> None:
    return _submission._cancel_unclaimed_native_run(_REPORTING_OWNER, run_id)


def _handle_plan_operation(context):
    return handlers._handle_plan_operation(_REPORTING_OWNER, context)


def _retry_plan_operation(task):
    """旧 Run 首次重跑补齐新增配置，已有快照保持原选择。"""
    return handlers._retry_plan_operation(_REPORTING_OWNER, task)


def register_actions() -> None:
    """Keep plan snapshot retry semantics available to a fresh Web process."""
    return handlers.register_actions(_REPORTING_OWNER)


def register_operation_handlers() -> bool:
    return handlers.register_operation_handlers(_REPORTING_OWNER)


def start_dispatcher() -> bool:
    return handlers.start_dispatcher(_REPORTING_OWNER)


_country_proxy_source = settings._country_proxy_source


def _submit_native_plan(
    *, account_id: int, email: str, trigger: str, timezone_offset_min: str,
    batch_id: str | None, idempotency_key: str | None,
    account_request_key: str | None = None, source_job_id: int | None = None,
) -> dict:
    return _submission._submit_native_plan(
        _REPORTING_OWNER,
        account_id=account_id,
        email=email,
        trigger=trigger,
        timezone_offset_min=timezone_offset_min,
        batch_id=batch_id,
        idempotency_key=idempotency_key,
        account_request_key=account_request_key,
        source_job_id=source_job_id,
    )


def enqueue_account_plan_check(
    *,
    account_id: int,
    email: str,
    access_token: str,
    trigger: str,
    proxy: str | None = None,
    timezone_offset_min: str = "-",
    batch_id: str | None = None,
    idempotency_key: str | None = None,
    account_request_key: str | None = None,
    source_job_id: int | None = None,
) -> dict:
    """Persist a plan check in the native operation queue when available."""
    return _submission.enqueue_account_plan_check(
        _REPORTING_OWNER,
        account_id=account_id,
        email=email,
        access_token=access_token,
        trigger=trigger,
        proxy=proxy,
        timezone_offset_min=timezone_offset_min,
        batch_id=batch_id,
        idempotency_key=idempotency_key,
        account_request_key=account_request_key,
        source_job_id=source_job_id,
    )


def queue_settings() -> dict:
    return {
        "workers": configured_workers(),
        "registration_workers": _WORKERS,
        "queue_limit": _QUEUE_LIMIT,
        "min_interval": _float_setting("PLAN_CHECK_MIN_INTERVAL", 0.4, 0.0, 30.0),
        "jitter": _float_setting("PLAN_CHECK_JITTER", 0.3, 0.0, 30.0),
    }


register_actions()
