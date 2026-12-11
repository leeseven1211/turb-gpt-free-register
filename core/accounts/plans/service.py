# -*- coding: utf-8 -*-
"""套餐、Go / Plus 优惠查询后台队列。"""
from __future__ import annotations

import logging
import os
import random
import sys
import threading
import time
import uuid as uuid
from datetime import datetime

from config import proxy as proxy_cfg
from config.schema import get_config_snapshot as get_config_snapshot
from core.operations.diagnostics.adapters import accounts_health
from core.operations.runtime import OperationCancelled as OperationCancelled
from core.operations import run_log as task_run_log  # noqa: F401
from core.operations import task_gateway as account_task_store
from core.storage import accounts as db
from core.accounts.plans import (
    country_execution, execution, handlers, reporting, result_presentation, result_summary, settings,
)
from core.accounts.plans import submission as _submission
from core.accounts.plans.client import check_account_plan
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
    try:
        value = int(getattr(proxy_cfg, name, default) or default)
    except (TypeError, ValueError):
        value = default
    return max(lower, min(upper, value))


def _float_setting(name: str, default: float, lower: float, upper: float) -> float:
    try:
        value = float(getattr(proxy_cfg, name, default) or 0.0)
    except (TypeError, ValueError):
        value = default
    return max(lower, min(upper, value))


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
    """支付预检遵循入队快照，兼容缺少该字段的历史任务。"""
    return bool(_snapshot_value(
        config_snapshot, "payment_methods_enabled",
        getattr(proxy_cfg, "PLAN_CHECK_PAYMENT_METHODS_ENABLED", False),
    ))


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
    """为所有查询线程分配错开的请求启动时间。"""
    global _NEXT_REQUEST_AT
    min_interval = _float_setting(
        "PLAN_CHECK_MIN_INTERVAL", 0.4, 0.0, 30.0,
    ) if config_snapshot is None else max(
        0.0,
        min(30.0, float(_snapshot_value(config_snapshot, "min_interval", 0.4) or 0.0)),
    )
    jitter = _float_setting(
        "PLAN_CHECK_JITTER", 0.3, 0.0, 30.0,
    ) if config_snapshot is None else max(
        0.0,
        min(30.0, float(_snapshot_value(config_snapshot, "jitter", 0.3) or 0.0)),
    )
    with _RATE_LOCK:
        now = time.monotonic()
        scheduled = max(now, _NEXT_REQUEST_AT) + (random.uniform(0.0, jitter) if jitter else 0.0)
        _NEXT_REQUEST_AT = scheduled + min_interval
    wait_seconds = scheduled - now
    if deadline_at is None:
        if wait_seconds > 0:
            time.sleep(wait_seconds)
        return
    while True:
        _checkpoint(operation_context, "套餐限速等待时检查取消状态")
        remaining = deadline_at - time.time()
        if remaining <= 0:
            raise TimeoutError("国家查询总期限已到")
        wait_seconds = scheduled - time.monotonic()
        if wait_seconds <= 0:
            return
        time.sleep(min(.25, wait_seconds, remaining))


def _registration_recheck_delay(config_snapshot: dict | None = None) -> float:
    if config_snapshot is None:
        return _float_setting("PLAN_CHECK_REGISTRATION_RECHECK_DELAY", 2.0, 0.0, 30.0)
    try:
        value = float(_snapshot_value(config_snapshot, "registration_recheck_delay", 2.0) or 0.0)
    except (TypeError, ValueError):
        value = 2.0
    return max(0.0, min(30.0, value))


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
    """执行套餐查询和新注册账号复查，不负责队列/数据库状态流转。"""
    _wait_for_rate_slot(config_snapshot)
    query_kwargs = {
        "proxy": proxy,
        "timezone_offset_min": timezone_offset_min,
    }
    if config_snapshot is not None:
        try:
            timeout = max(
                1.0,
                min(60.0, float(_snapshot_value(config_snapshot, "plan_check_timeout", 15.0) or 15.0)),
            )
        except (TypeError, ValueError):
            timeout = 15.0
        try:
            max_attempts = max(
                1,
                min(4, int(_snapshot_value(config_snapshot, "plan_check_max_attempts", 2) or 1)),
            )
        except (TypeError, ValueError):
            max_attempts = 2
        try:
            retry_delay = max(
                0.0,
                min(30.0, float(_snapshot_value(config_snapshot, "plan_check_retry_delay", 1.5) or 0.0)),
            )
        except (TypeError, ValueError):
            retry_delay = 1.5
        query_kwargs.update({
            "timeout": timeout,
            "max_attempts": max_attempts,
            "retry_delay": retry_delay,
        })
    if session is not None:
        query_kwargs["session"] = session
    if include_checkout and not str(trigger).startswith("registration"):
        query_kwargs.update(include_checkout=True, checkout_country=checkout_country,
                            checkout_checkpoint=checkout_checkpoint)
    result = check_account_plan(access_token, **query_kwargs)
    query_history = [_plan_query_record(result, phase="initial")]

    recheck_delay = _registration_recheck_delay(config_snapshot)
    should_recheck = (
        trigger == "registration_auto"
        and recheck_delay > 0
        and bool(result.get("ok"))
        and str(result.get("current_plan_type") or "").lower() == "free"
        and not bool(result.get("plus_promo_eligible", result.get("plus_trial_eligible")))
    )
    if should_recheck:
        logger.info("[Plan] 新账号暂未发现 Plus 优惠，%.1fs 后复查一次: %s", recheck_delay, email)
        time.sleep(recheck_delay)
        _wait_for_rate_slot(config_snapshot)
        recheck_kwargs = {
            "proxy": proxy,
            "timezone_offset_min": timezone_offset_min,
            "max_attempts": 1,
        }
        if config_snapshot is not None:
            try:
                recheck_kwargs["timeout"] = max(
                    1.0,
                    min(60.0, float(_snapshot_value(config_snapshot, "plan_check_timeout", 15.0) or 15.0)),
                )
                recheck_kwargs["retry_delay"] = max(
                    0.0,
                    min(30.0, float(_snapshot_value(config_snapshot, "plan_check_retry_delay", 1.5) or 0.0)),
                )
            except (TypeError, ValueError):
                recheck_kwargs.update({"timeout": 15.0, "retry_delay": 1.5})
        if session is not None:
            recheck_kwargs["session"] = session
        recheck_result = check_account_plan(access_token, **recheck_kwargs)
        query_history.append(_plan_query_record(recheck_result, phase="registration_recheck"))
        if recheck_result.get("ok"):
            result = recheck_result
        else:
            logger.warning(
                "[Plan] 新账号资格复查失败，保留首次成功结果: %s, %s",
                email,
                recheck_result.get("error") or "未知错误",
            )
    result["promotion_query_history"] = query_history
    return result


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
    """Reuse the account registration device for the plan request.

    OpenAI's accounts/check can return different promotion payloads depending on
    the request device. Accounts registered by the Rust/Windows driver probe with
    the same stored device profile; accounts without one keep the legacy path.
    """
    if os.getenv("TURB_PLAN_REUSE_REGISTRATION_PROFILE", "1") != "1":
        return None
    try:
        from core.storage.accounts import device_profiles
        from core.auth.protocol.session import BrowserSession

        saved = device_profiles.load_profile(int(account_id), str(email or "")) or {}
        browser_profile = saved.get("browser_profile") or {}
        device_id = str(saved.get("device_id") or "").strip()
        if not device_id or not isinstance(browser_profile, dict) or not browser_profile:
            return None
        from config.browser import (
            build_browser_environment, resolve_chrome_identity, resolve_impersonate,
        )

        saved_impersonate = str(saved.get("impersonate") or browser_profile.get("impersonate") or "").strip()
        # The Rust pool can contain Chrome versions not shipped by the installed
        # curl_cffi (for example chrome140/chrome149). Keep the Windows device
        # facts but align the claimed UA/client hints/TLS with a supported build.
        resolved_impersonate = resolve_impersonate(saved_impersonate or "chrome146")
        chrome_identity = resolve_chrome_identity(resolved_impersonate)
        built_profile = build_browser_environment(
            {}, base_profile=dict(browser_profile), chrome_identity=chrome_identity,
        )
        built_profile["impersonate"] = resolved_impersonate
        identity = {
            "device_id": device_id,
            "browser_profile": built_profile,
            "chrome_identity": chrome_identity,
        }
        return BrowserSession(
            proxy=route.proxy_url,
            detect_exit_geo=False,
            identity=identity,
            preserve_identity=True,
        )
    except Exception:
        logger.warning("[Plan] 读取账号注册画像失败，回退到默认查询画像", exc_info=True)
        return None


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
    account_id = int(account_id)
    trigger = str(trigger or "registration_auto")
    if not db.claim_account_plan_check(acc_id=account_id, trigger=trigger):
        return {"ok": False, "busy": True, "error": "该账号正在查询套餐"}
    task_id = account_task_store.create_task(
        task_type="plan_check",
        account_id=account_id,
        email=str(email or "").strip(),
        trigger=trigger,
    )
    reporter = TaskReporter(task_id)
    preflight_open = True
    writeback_diagnostic = {}
    try:
        if not db.mark_account_plan_check_running(account_id):
            reporter.finish(
                status="cancelled",
                message="账号已删除或套餐查询状态已被重置",
                diagnostic=accounts_health.stopped("preflight", "plan_check"),
            )
            return {"ok": False, "error": "账号已删除或套餐查询状态已被重置"}
        reporter.start(message="注册完成，开始自动查询套餐")
        reporter.stage("preflight", "success", "注册后套餐查询预检通过")
        preflight_open = False
        reporter.stage("network", "success", "复用注册任务网络线路")
        reporter.stage("plan_check", "running", "复用注册线路请求套餐接口")
        query_kwargs = {
            "email": str(email or "").strip(),
            "access_token": str(access_token or "").strip(),
            "trigger": trigger,
            "proxy": str(proxy or "").strip(),
            "timezone_offset_min": str(timezone_offset_min or "-"),
        }
        if session is not None:
            query_kwargs["session"] = session
        if config_snapshot is not None:
            query_kwargs["config_snapshot"] = config_snapshot
        result = _query_account_plan(
            **query_kwargs,
        )
        _record_promotion_queries(reporter, result)
        _observe_plan_writeback(lambda: db.update_account_plan_check(acc_id=account_id, result=result),
                                result=result, diagnostic=writeback_diagnostic)
        _log_plan_result(str(email or "").strip(), trigger, result)
        reporter.stage(
            "plan_check", "success" if result.get("ok") else "failed",
            "注册后套餐查询成功" if result.get("ok") else "注册后套餐查询失败",
            level="INFO" if result.get("ok") else "ERROR",
            detail={
                "http_status": result.get("http_status"),
                "current_plan_type": result.get("current_plan_type"),
                "plus_promo_kind": result.get("plus_promo_kind"),
                "account_promotions": result.get("account_promotions"),
            },
        )
        summary = _plan_result_summary(result)
        status = "success" if result.get("ok") else "failed"
        reporter.finish(
            status=status,
            message="注册后套餐查询成功" if result.get("ok") else "注册后套餐查询失败",
            error=result.get("error") if not result.get("ok") else None,
            result_summary=summary,
            diagnostic=accounts_health.plan_observation(
                result, summary=summary, status=status, writeback=writeback_diagnostic,
            ),
            route={"network_route": "registration_proxy", "proxy_used": proxy},
            validation_method="access_token",
        )
        return result
    except Exception as exc:
        result = {
            "ok": False,
            "checked_at": datetime.now().isoformat(timespec="seconds"),
            "error": f"{type(exc).__name__}: {str(exc)[:180]}",
        }
        try:
            db.update_account_plan_check(acc_id=account_id, result=result)
        except Exception:
            logger.exception("[Plan] 写入同步查询异常状态失败: account_id=%s", account_id)
        logger.exception("[Plan] 注册代理同步查询异常: %s", email)
        reporter.stage(
            "preflight" if preflight_open else "plan_check", "failed",
            "注册后套餐查询预检失败" if preflight_open else "注册后套餐查询异常",
            level="ERROR", detail={"error": result["error"]},
        )
        reporter.finish(
            status="failed",
            message="注册后套餐查询异常",
            error=result["error"],
            diagnostic=accounts_health.plan_observation(
                writeback_diagnostic.get("result", result), summary={}, status="failed",
                stage="preflight" if preflight_open else "plan_check", exception=exc, writeback=writeback_diagnostic,
            ),
            route={"network_route": "registration_proxy", "proxy_used": proxy},
            validation_method="access_token",
        )
        return result


_numeric_batch_id = _submission._numeric_batch_id
_native_response = _submission._native_response


def _cancel_unclaimed_native_run(run_id: int | None) -> None:
    return _submission._cancel_unclaimed_native_run(_REPORTING_OWNER, run_id)


def _handle_plan_operation(context):
    if context.account_id is None:
        _ReporterAdapter(context.task_id, context).stage("preflight", "failed", "套餐查询缺少账号", level="ERROR")
        context.finish(status="failed", message="套餐查询缺少账号", error="套餐查询缺少账号",
                       diagnostic={"primary": accounts_health.issue(
                           "maintenance_account_missing", stage="preflight", operation="plan_check", component="account",
                       )})
        return None
    data = context.run.get("data") if isinstance(context.run.get("data"), dict) else {}
    account = db.get_account(int(context.account_id))
    if not account:
        context.finish(status="cancelled", message="账号不存在，取消套餐查询", error="账号不存在",
                       diagnostic=accounts_health.stopped("preflight", "plan_check"))
        return None
    access_token = str((account or {}).get("access_token") or "").strip()
    email = str((account or {}).get("email") or context.email or "").strip()
    standalone = not str(context.run.get("trigger") or "").startswith("registration")
    auto_refresh = standalone and bool(_snapshot_value(context.config_snapshot, "auto_refresh_at_enabled", False))
    if not access_token and not auto_refresh:
        error = "账号缺少 access_token"
        _ReporterAdapter(context.task_id, context).stage("preflight", "failed", error, level="ERROR")
        db.update_account_plan_check(
            acc_id=int(context.account_id),
            result={"ok": False, "status": "failed", "error": error},
        )
        context.finish(status="failed", message=error, error=error,
                       diagnostic=accounts_health.plan_observation(
                           {"error": error}, summary={}, status="failed", stage="preflight",
                       ))
        return None
    with context.lease(resource_family="openai_interactive", scope_kind="final"):
        with operation_log_context(context, stage="preflight"):
            recovery = None
            if auto_refresh:
                from core.accounts.plans.at_recovery import PlanAtRecovery
                recovery = PlanAtRecovery(context, account_id=int(context.account_id), email=email,
                                          config_snapshot=context.config_snapshot)
            _run_plan_check(
                account_id=int(context.account_id),
                email=email,
                access_token=access_token,
                trigger=str(context.run.get("trigger") or "manual"),
                proxy=None,
                timezone_offset_min=str(data.get("timezone_offset_min") or "-"),
                task_id=int(context.task_id),
                operation_context=context,
                release_queue_slot=False,
                config_snapshot=context.config_snapshot,
                proxy_source=str(
                    data.get("proxy_source")
                    or _snapshot_value(context.config_snapshot, "route_source")
                    or ""
                ).strip() or None,
                countries=data.get("countries") if isinstance(data.get("countries"), list) else None,
                at_recovery=recovery,
            )
    return None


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
