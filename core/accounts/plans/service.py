# -*- coding: utf-8 -*-
"""套餐、Go / Plus 优惠查询后台队列。"""
from __future__ import annotations

import logging
import os
import random
import threading
import time
import uuid
from datetime import datetime

from config import proxy as proxy_cfg
from config.schema import get_config_snapshot
from core.operations.diagnostics.adapters import accounts_health
from core.operations.runtime import OperationCancelled
from core.operations import run_log as task_run_log
from core.operations import task_gateway as account_task_store
from core.storage import accounts as db
from core.accounts.plans.client import check_account_plan
from core.accounts.plans.promotion import (
    normalize_duration_num_periods, normalize_duration_period, primary_plan_promotion,
    promotion_label, sanitize_promotion_text,
)
from core.operations.reporter import TaskReporter
from core.operations.executor import configured_workers, operation_log_context
from core.operations.executor import executor as _ACCOUNT_EXECUTOR
from core.accounts.liveness.service import LIVE_CONFIG_ALLOWLIST

logger = logging.getLogger('core.plan_check_service')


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

# Only stable, non-sensitive execution settings are copied into a durable
# Run.  The actual proxy URL/API token remains an on-demand resource owned by
# the account/HTTP clients and is never part of task data.
PLAN_CONFIG_ALLOWLIST = {
    **LIVE_CONFIG_ALLOWLIST,
    "plan_check_timeout": "PLAN_CHECK_TIMEOUT",
    "plan_check_max_attempts": "PLAN_CHECK_MAX_ATTEMPTS",
    "plan_check_retry_delay": "PLAN_CHECK_RETRY_DELAY",
    "registration_recheck_delay": "PLAN_CHECK_REGISTRATION_RECHECK_DELAY",
    "min_interval": "PLAN_CHECK_MIN_INTERVAL",
    "jitter": "PLAN_CHECK_JITTER",
    "route_source": "ACCOUNT_PLAN_CHECK_PROXY_MODE",
    "driver": "ACCOUNT_PLAN_CHECK_DRIVER",
    "proxy_allow_reuse": "PLAN_CHECK_PROXY_ALLOW_REUSE",
    "proxy_reuse_limit": "PLAN_CHECK_PROXY_REUSE_LIMIT",
    "countries": "PLAN_CHECK_COUNTRIES",
    "country_wait_timeout": "PLAN_CHECK_COUNTRY_WAIT_TIMEOUT",
    "payment_methods_enabled": "PLAN_CHECK_PAYMENT_METHODS_ENABLED",
    "auto_refresh_at_enabled": "PLAN_CHECK_AUTO_REFRESH_AT_ENABLED",
    "legacy_route_source": "ACCOUNT_ACTION_PROXY_MODE",
    "registration_route_source": "REGISTRATION_PROXY_MODE",
}


def _snapshot_value(snapshot, key: str, default=None):
    if isinstance(snapshot, dict) and key in snapshot:
        return snapshot[key]
    return default


def _payment_methods_enabled(config_snapshot: dict | None = None) -> bool:
    """支付预检遵循入队快照，兼容缺少该字段的历史任务。"""
    return bool(_snapshot_value(
        config_snapshot, "payment_methods_enabled",
        getattr(proxy_cfg, "PLAN_CHECK_PAYMENT_METHODS_ENABLED", False),
    ))


def _captured_proxy_source(purpose: str) -> str | None:
    """Resolve the effective route once, without persisting its URL/secret."""
    try:
        from core.proxy.account_routes import account_action_proxy_mode

        return str(account_action_proxy_mode(purpose) or "").strip() or None
    except Exception:
        logger.exception("[Plan] 读取账号动作线路配置失败: purpose=%s", purpose)
        return None


class _ReporterAdapter:
    """Route the established reporter calls to a native operation context."""

    def __init__(self, task_id: int | None, context=None, *, finish_operation: bool = True,
                 diagnostic_result: dict | None = None):
        self._legacy = TaskReporter(task_id) if context is None else None
        self._context = context
        self._finish_operation = finish_operation
        self._diagnostic_result = diagnostic_result

    def start(self, message: str = "开始执行") -> None:
        if self._context is None:
            self._legacy.start(message)
        else:
            self._native_report("preflight", state="running", message=message)

    def _native_report(self, stage: str, **event):
        task_run_log.set_current_stage(
            stage, task_id=getattr(self._context, "task_id", None),
            run_id=getattr(self._context, "run_id", None),
        )
        result = self._context.report(stage=stage, **event)
        if isinstance(result, dict):
            task_run_log.set_current_stage(
                stage,
                event_id=result.get("event_id", result.get("id")),
                event_uuid=result.get("event_uuid"),
                source_event_id=result.get("source_event_id"),
                source_system=result.get("source_system"),
                main_step_id=result.get("main_step_id"),
            )
        return result

    def stage(self, stage: str, state: str, message: str, **kwargs) -> None:
        if self._context is None:
            self._legacy.stage(stage, state, message, **kwargs)
        else:
            self._native_report(stage, state=state, message=message, **kwargs)

    def note(self, message: str, *, stage: str = "event", **kwargs) -> None:
        if self._context is None:
            self._legacy.note(message, stage=stage, **kwargs)
        else:
            self._native_report(stage, message=message, **kwargs)

    def resource(self, event_type: str, message: str, *, stage: str = "network", **kwargs) -> None:
        if self._context is None:
            self._legacy.resource(event_type, message, stage=stage, **kwargs)
        else:
            self._native_report(stage, message=message, event_type=event_type, **kwargs)

    def finish(self, *, status: str, message: str, **kwargs) -> None:
        diagnostic = kwargs.get("diagnostic")
        if self._diagnostic_result is not None and diagnostic:
            self._diagnostic_result.update(diagnostic)
        if not self._finish_operation:
            self.stage(
                "plan_check", "success" if status in {"success", "partial_success"} else "failed",
                message, detail={
                    "status": status,
                    **({"partial_success": True} if status == "partial_success" else {}),
                    **dict(kwargs.get("result_summary") or {}),
                },
            )
            return
        if self._context is None:
            self._legacy.finish(status=status, message=message, **kwargs)
            return
        summary = dict(kwargs.get("result_summary") or {})
        for key in ("route", "validation_method"):
            if kwargs.get(key) is not None:
                summary[key] = kwargs[key]
        self._context.finish(
            status=status,
            message=message,
            error=kwargs.get("error"),
            result_summary=summary,
            diagnostic=diagnostic,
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
    record = {
        "phase": phase,
        "ok": bool(result.get("ok")),
        "http_status": result.get("http_status"),
        "checked_at": result.get("checked_at"),
        "current_plan_type": result.get("current_plan_type"),
    }
    if not result.get("ok"):
        record["error"] = sanitize_promotion_text(result.get("error"))
    for key in ("account_promotions", "promotion_query_snapshot"):
        if key in result:
            record[key] = result[key]
    return record


def _record_promotion_queries(reporter, result: dict) -> None:
    """每次响应单独写入任务事件，证据保持扁平以兼容日志深度限制。"""
    records = result.get("promotion_query_history")
    if not isinstance(records, list):
        records = [_plan_query_record(result, phase="initial")]
    for record in records:
        detail = {key: value for key, value in record.items() if key != "promotion_query_snapshot"}
        snapshot = record.get("promotion_query_snapshot")
        if isinstance(snapshot, dict):
            detail.update(snapshot)
        reporter.note(
            "已保存套餐优惠响应记录", stage="plan_check",
            event_type="promotion.query.recorded", detail=detail,
        )


def _plan_promotion_log_summary(result: dict) -> str:
    """只概述本次响应，缺少套餐记录时不能推断为无优惠。"""
    raw = result.get("account_promotions")
    promotions = [item for item in raw if isinstance(item, dict)] if isinstance(raw, list) else []
    summaries = []
    for plan, label in (("team", "Team"), ("plus", "Plus"), ("go", "Go")):
        items = [item for item in promotions if item.get("plan") == plan]
        if not items:
            description = "未记录"
        else:
            selected = primary_plan_promotion(items, plan)
            if selected.get("kind") not in {"free_trial", "discount", "other_promo", "none"}:
                description = "活动未识别"
            else:
                description = promotion_label({f"plus_promo_{key}": selected.get(key) for key in (
                    "kind", "discount_percentage", "duration_num_periods", "duration_period",
                )})
                if selected.get("kind") == "other_promo":
                    periods = normalize_duration_num_periods(selected.get("duration_num_periods"))
                    period = normalize_duration_period(selected.get("duration_period"))
                    unit = {"day": "天", "week": "周", "month": "个月", "year": "年"}.get(
                        (period or "").lower(), period,
                    )
                    if periods is not None and unit:
                        description += f" {periods} {unit}"
        summaries.append(f"{label}：{description}")
    return "；".join(summaries)


def _checkout_summary(result: dict) -> dict:
    """套餐成功与支付预检成功分别统计，半价不按零金额判断成功。"""
    items = [item for item in (result.get("account_promotions") or []) if isinstance(item, dict)
             and item.get("plan") == "plus" and item.get("checkout_status") in {"success", "failed", "skipped"}
             and not item.get("stale")]
    succeeded = sum(item.get("checkout_status") == "success" for item in items)
    failed = sum(item.get("checkout_status") != "success" for item in items)
    return {"checkout_check_count": len(items), "checkout_success_count": succeeded,
            "checkout_failed_count": failed}


def _checkout_message(result: dict) -> str:
    counts = _checkout_summary(result)
    return (f"；支付预检 {counts['checkout_success_count']}/{counts['checkout_check_count']} 成功"
            if counts["checkout_check_count"] else "")


def _plan_result_summary(result: dict) -> dict:
    """把套餐结果和活动证据写入每次任务，避免账号快照更新后丢失历史。"""
    keys = (
        "http_status", "current_plan_type", "plus_trial_eligible",
        "plus_discount_eligible", "plus_promo_kind", "plus_promo_discount_percentage",
        "plus_promo_duration_num_periods", "plus_promo_duration_period",
        "checked_at", "token_expires_at", "plan_check_countries", "plan_check_partial",
        "country_success_count", "country_total_count", "failed_countries", "auto_refresh_at",
    )
    summary = {
        "ok": bool(result.get("ok")),
        "cancelled": result.get("cancelled") is True,
        **{key: result.get(key) for key in keys},
    }
    from core.bulk_operations.plan_report_evidence import plan_report_snapshot
    summary["plan_report_evidence"] = plan_report_snapshot(result)
    if result.get("ok") is not True:
        from core.accounts.plans.errors import classify_plan_failure
        issue = classify_plan_failure(result, local_check_observed=True).get("code")
        if issue in {"token_missing", "token_local_expired", "token_http_401"}:
            summary["plan_at_issue"] = issue
    summary.update(_checkout_summary(result))
    from core.accounts.plans.errors import country_failures_from_summary
    summary["country_failures"] = country_failures_from_summary(result)
    for key in ("account_promotions", "promotion_query_snapshot"):
        if key in result:
            summary[key] = result[key]
    if isinstance(result.get("promotion_query_history"), list):
        # 完整证据按响应保存在独立任务事件中，摘要只保存查询索引。
        summary["promotion_query_history"] = [
            {key: record.get(key) for key in ("phase", "country", "ok", "http_status", "checked_at", "current_plan_type")}
            for record in result["promotion_query_history"]
        ]
    return summary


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
    from core.proxy.account_routes import acquire_account_proxy
    from core.accounts.plans.countries import aggregate_country_results, now_iso
    from core.storage.accounts import plan_countries

    from config.countries import normalize_plan_check_countries
    countries = normalize_plan_check_countries(countries)
    include_checkout = _payment_methods_enabled(config_snapshot) and not str(trigger).startswith("registration")
    timeout = max(1, min(60, float(_snapshot_value(config_snapshot, "plan_check_timeout", 15))))
    attempts = max(1, min(4, int(_snapshot_value(config_snapshot, "plan_check_max_attempts", 2))))
    wait_timeout = float(_snapshot_value(config_snapshot, "country_wait_timeout", getattr(proxy_cfg, "PLAN_CHECK_COUNTRY_WAIT_TIMEOUT", 60)))
    rate_budget = (float(_snapshot_value(config_snapshot, "min_interval", .4)) + float(_snapshot_value(config_snapshot, "jitter", .3))) * (configured_workers() + 1)
    budget = len(countries) * (wait_timeout + timeout * (attempts + 1) + 30 * (attempts - 1) + rate_budget + 35)
    if at_recovery is not None:
        budget += at_recovery.budget_seconds
    rows, progress = plan_countries.initialize_country_checks(
        account_id, countries, fence=fence, budget_seconds=budget,
        wait_seconds=wait_timeout, max_attempts=attempts,
    )
    countries = list(progress["countries"])
    attempts = progress["max_attempts"]
    any_plan_queried = False
    if at_recovery is not None and at_recovery.needs_refresh(access_token):
        refreshed = at_recovery.refresh(access_token, reason="token_missing" if not access_token else "token_local_expired")
        if refreshed:
            access_token = refreshed
        else:
            for country in countries:
                if progress["countries"][country]["pending"]:
                    rows, progress = plan_countries.update_country_progress(
                        account_id, country, progress, action="result", fence=fence,
                        result={"ok": False, "error": "自动刷新 AT 失败：" + at_recovery.summary.get("error", "认证未完成"), "checked_at": now_iso()},
                    )
    while any(state["pending"] for state in progress["countries"].values()):
        made_progress = False
        for country in countries:
            state = progress["countries"][country]
            if not state["pending"]:
                continue
            _checkpoint(operation_context, "逐国查询前检查取消状态")
            now = time.time()
            expired = progress["deadline_at"] - now < 2
            exhausted = state["http_attempts"] >= attempts + state.get("auth_retry_allowance", 0)
            no_supply_budget = state["wait_used"] >= progress["wait_limit"]
            if expired or exhausted or no_supply_budget:
                error = "国家查询总期限已到" if expired else "该国家请求次数已耗尽" if exhausted else "该国库存暂缺，累计等待预算已耗尽"
                rows, progress = plan_countries.update_country_progress(
                    account_id, country, progress, action="result", fence=fence,
                    result={"ok": False, "error": error, "checked_at": now_iso()},
                )
                made_progress = True
                continue
            if state.get("retry_not_before", 0) > now:
                continue
            made_progress = True
            route = None
            answer = None
            plan_session = None
            rows, progress = plan_countries.update_country_progress(
                account_id, country, progress, action="wait_start", fence=fence, slice_seconds=5,
            )
            state = progress["countries"][country]
            try:
                reporter.stage("network", "running", f"正在申请 {country} 套餐查询线路")
                def report_wait(message, selected=country):
                    _checkpoint(operation_context, "等待国家代理时检查取消状态")
                    reporter.note(f"{selected} · {message}", stage="network")
                try:
                    # 切片持久化与进度上报已消耗的时间不能再次交给线路领取。
                    slice_timeout = min(state["wait_slice_deadline_at"], progress["deadline_at"]) - time.time()
                    if slice_timeout <= 0:
                        raise TimeoutError("国家线路等待切片期限已到")
                    route = acquire_account_proxy(
                        account_id=account_id, email=email, purpose="plan-check", region=country,
                        source=proxy_source or _snapshot_value(config_snapshot, "route_source") or None,
                        allow_reuse=bool(_snapshot_value(config_snapshot, "proxy_allow_reuse", getattr(proxy_cfg, "PLAN_CHECK_PROXY_ALLOW_REUSE", True))),
                        reuse_limit=int(_snapshot_value(config_snapshot, "proxy_reuse_limit", getattr(proxy_cfg, "PLAN_CHECK_PROXY_REUSE_LIMIT", 3))),
                        timeout=slice_timeout,
                        cancel=lambda: _checkpoint(operation_context, "等待国家代理时检查取消状态"),
                        progress_callback=report_wait,
                    )
                    from core.accounts.operation_results import own_account_route
                    route = own_account_route(
                        operation_context, route, purpose="plan-check", actor_scope="owner_process",
                    )
                except TimeoutError:
                    rows, progress = plan_countries.update_country_progress(
                        account_id, country, progress, action="wait_timeout", fence=fence,
                    )
                    reporter.note(f"{country} 库存暂缺，继续其他国家后补试", stage="network")
                    continue
                rows, progress = plan_countries.update_country_progress(
                    account_id, country, progress, action="wait_end", fence=fence,
                )
                route_info = route.public_dict()
                actual_country = str(route_info.get("proxy_region") or getattr(route, "region", "") or "").upper()
                if actual_country != country:
                    raise ValueError(f"请求 {country} 出口，实际检测为 {actual_country or '未知'}，未执行该国查询；请使用支持指定国家的代理来源")
                reporter.resource("resource.acquired", message=f"已领取 {country} 查询线路", detail={**route_info, "country": country})
                reporter.stage("network", "success", f"{country} 查询线路已就绪")
                any_plan_queried = True
                reporter.stage("plan_check", "running", f"正在查询 {country} 套餐优惠")
                _checkpoint(operation_context)
                _wait_for_rate_slot(config_snapshot, deadline_at=progress["deadline_at"],
                                    operation_context=operation_context)
                _checkpoint(operation_context)
                remaining = progress["deadline_at"] - time.time()
                if remaining < 2:
                    raise TimeoutError("国家查询总期限已到")
                rows, progress = plan_countries.update_country_progress(
                    account_id, country, progress, action="http_start", fence=fence,
                )
                remaining = progress["deadline_at"] - time.time()
                if remaining < 2:
                    raise TimeoutError("国家查询总期限已到")
                # 一轮套餐请求仍可能附带一次额度请求，两次共用剩余期限。
                # 换线也共用 Run 中已冻结的套餐请求总次数。
                plan_session = _plan_check_session(route, account_id, email)
                plan_kwargs = ({"session": plan_session} if plan_session is not None
                               else {"proxy": route.proxy_url})
                answer = check_account_plan(
                    access_token, **plan_kwargs, timezone_offset_min=timezone_offset_min,
                    timeout=min(timeout, remaining / 2), max_attempts=1, retry_delay=0,
                    deadline_at=progress["deadline_at"],
                    include_checkout=include_checkout, checkout_country=country,
                    checkout_checkpoint=lambda message: _checkpoint(operation_context, message),
                )
                answer.update({key: value for key, value in route_info.items() if key not in {"proxy_used", "proxy_url"}})
            except (account_task_store.OperationLeaseLost, OperationCancelled):
                raise
            except (account_task_store.OperationSettlementPending, account_task_store.OperationSettlementConflict, account_task_store.OperationSettlementFenced):
                raise
            except Exception as exc:
                answer = {"ok": False, "checked_at": now_iso(), "error": sanitize_promotion_text(f"{type(exc).__name__}: {exc}")}
            finally:
                if plan_session is not None:
                    try:
                        plan_session.close()
                    except Exception:
                        pass
                if route is not None:
                    from core.accounts.operation_results import AccountRouteCleanup
                    if isinstance(route, AccountRouteCleanup):
                        route.record_cleanup_facts({
                            "operation_stage": "plan_country",
                            "completed_steps": [
                                code for code, state in progress["countries"].items() if not state["pending"]
                            ],
                            "observed_steps": [{
                                "country": country, "ok": bool(answer.get("ok")),
                                "http_status": answer.get("http_status"),
                                "local_business_writeback_confirmed": False,
                            }] if isinstance(answer, dict) else [],
                            "unexecuted_steps": [
                                code for code, state in progress["countries"].items()
                                if state["pending"] and (code != country or answer is None)
                            ],
                        })
                    route.release(reason=f"plan-check-{account_id}-{country}", **(
                        {"fault": True} if answer and answer.get("proxy_transport_failure") is True else {}
                    ))
            _checkpoint(operation_context, "保存国家查询结果前检查取消状态")
            state = progress["countries"][country]
            retry = (not answer.get("ok") and bool(answer.get("retryable"))
                     and answer.get("http_status") not in {401, 403, 429}
                     and state["http_attempts"] < attempts)
            delay = max(0, min(30, float(_snapshot_value(config_snapshot, "plan_check_retry_delay", 1.5)))) * state["http_attempts"] if retry else 0
            rows, progress = plan_countries.update_country_progress(
                account_id, country, progress, action="result", fence=fence,
                result=answer, retry=retry, retry_delay=min(30, delay),
            )
            records = [{**_plan_query_record(answer, phase="initial"), "country": country}]
            _record_promotion_queries(reporter, {**answer, "promotion_query_history": records})
            if (at_recovery is not None and answer.get("http_status") == 401
                    and not at_recovery.summary.get("attempted")):
                refreshed = at_recovery.refresh(access_token, reason="token_http_401")
                if refreshed:
                    access_token = refreshed
                    rows, progress = plan_countries.update_country_progress(
                        account_id, country, progress, action="auth_retry", fence=fence,
                    )
            query_detail = dict(records[0])
            snapshot = query_detail.pop("promotion_query_snapshot", None)
            if isinstance(snapshot, dict):
                query_detail.update(snapshot)
            reporter.note(
                (f"{country} 套餐查询成功：{_plan_promotion_log_summary(answer)}"
                 if answer.get("ok") else f"{country} 套餐查询失败，继续其他国家"),
                stage="plan_check", level="INFO" if answer.get("ok") else "WARNING",
                detail={**query_detail, "error": sanitize_promotion_text(answer.get("error"))},
            )
        if not made_progress:
            pending = [state for state in progress["countries"].values() if state["pending"]]
            if pending:
                # 领取立即超时也尊重原切片截止，轮转期间保持取消响应且不忙循环。
                wake_at = min(progress["deadline_at"], *(state["retry_not_before"] for state in pending))
                _checkpoint(operation_context, "国家补试等待时检查取消状态")
                time.sleep(max(.01, min(.25, wake_at - time.time())))
    history = [record for state in progress["countries"].values() for record in state["history"]]
    result = aggregate_country_results(rows)
    result["promotion_query_history"] = history
    if at_recovery is not None and at_recovery.summary:
        result["auto_refresh_at"] = at_recovery.summary
    if writeback_diagnostic is None:
        writeback_diagnostic = {}
    if _observe_plan_writeback(
        lambda: plan_countries.save_country_summary(account_id, result, fence=fence),
        result=result, diagnostic=writeback_diagnostic,
    ):
        _reconcile_extract_payment_after_plan(account_id, result, trigger=trigger)
    count = result["country_success_count"]
    message = f"国家查询完成：{count}/{len(countries)} 成功"
    if result["failed_countries"]:
        message += "；失败国家：" + "、".join(result["failed_countries"])
    message += _checkout_message(result)
    message += "\n" + "\n".join(
        f"{row['country']}：{_plan_promotion_log_summary(row.get('result') or {})}"
        if row.get("status") == "success" else f"{row['country']}：本次查询失败"
        for row in rows
    )
    task_status = ("partial_success" if result["ok"] and (result["plan_check_partial"] or _checkout_summary(result)["checkout_failed_count"])
                   else "success" if result["ok"] else "failed")
    if any_plan_queried:
        reporter.stage(
            "plan_check",
            "success" if result["ok"] else "failed",
            message,
            detail={
                **{key: result.get(key) for key in (
                    "current_plan_type", "checked_at", "plan_check_countries", "country_success_count",
                    "country_total_count", "failed_countries", "account_promotions",
                )},
                "country_results": [{key: row.get(key) for key in (
                    "country", "status", "checked_at", "http_status", "error",
                )} for row in rows],
                **({"partial_success": True} if task_status == "partial_success" else {}),
            },
        )
    summary = _plan_result_summary(result)
    reporter.finish(status=task_status, message=message,
                    error=result.get("error"), result_summary=summary, validation_method="access_token",
                    diagnostic=accounts_health.plan_observation(
                        result, summary=summary, status=task_status,
                        recovery=getattr(at_recovery, "diagnostic", None),
                        run_id=getattr(operation_context, "run_id", None), writeback=writeback_diagnostic,
                    ))
    return result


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


def _reconcile_extract_payment_after_plan(account_id: int, result: dict, *, trigger: str) -> None:
    """套餐结果已保存后，补齐原单扫码完成的支付事实。"""
    if (not result.get("ok") or str(trigger).startswith("registration")
            or str(result.get("current_plan_type") or "").strip().lower() not in {"plus", "pro"}):
        return
    from core.storage.extract_link import jobs as extract_link_jobs

    try:
        counts = extract_link_jobs.reconcile_completed_payments(account_id=int(account_id))
        if counts["confirmed"]:
            logger.info("[套餐] 已补齐原单支付与到账状态：account_id=%s confirmed=%s", account_id, counts["confirmed"])
        if counts["failed"]:
            logger.warning("[套餐] 原单支付状态补齐未完成：account_id=%s failed=%s", account_id, counts["failed"])
    except Exception as exc:
        # 支付记录补齐失败不抹掉已保存的套餐查询结果，启动时可再次补齐。
        logger.warning("[套餐] 原单支付状态补齐异常：account_id=%s error_type=%s", account_id, type(exc).__name__)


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
    account_route = None
    result = None
    reporter = _ReporterAdapter(task_id, operation_context, finish_operation=finish_operation,
                                diagnostic_result=diagnostic_result)

    writeback_diagnostic = {}

    def observe(value, summary, status, *, stage=None, exception=None):
        if writeback_diagnostic:
            value = writeback_diagnostic["result"]
            summary = _plan_result_summary(value)
        return accounts_health.plan_observation(
            value, summary=summary, status=status, stage=stage, exception=exception,
            recovery=getattr(at_recovery, "diagnostic", None), run_id=getattr(operation_context, "run_id", None),
            writeback=writeback_diagnostic,
        )
    preflight_open = True
    failure_stage = "preflight"
    multi_country = bool(countries) and not str(trigger).startswith("registration")
    fence = None
    if multi_country:
        from core.storage.accounts import plan_countries
    try:
        if multi_country:
            fence = getattr(operation_context, "execution_fence", None)
        _checkpoint(operation_context)
        if multi_country:
            marked = plan_countries.mark_country_task_running(account_id, fence=fence)
        else:
            marked = db.mark_account_plan_check_running(account_id)
        if not marked:
            reporter.finish(
                status="cancelled",
                message="账号已删除或套餐查询状态已被重置",
                diagnostic=accounts_health.stopped("preflight", "plan_check"),
            )
            return {"ok": False, "error": "账号已删除或套餐查询状态已被重置"}
        reporter.start(message="开始查询账号套餐")
        # 预检只覆盖本地任务/账号状态和冻结的选路配置；网络租约单独计入
        # network，避免线路申请异常被错误归到 plan_check。
        reporter.stage("preflight", "success", "套餐查询预检通过")
        preflight_open = False

        if multi_country:
            return _run_country_plan_checks(
                account_id=account_id, email=email, access_token=access_token, trigger=trigger,
                proxy=proxy, timezone_offset_min=timezone_offset_min, countries=countries,
                reporter=reporter, operation_context=operation_context,
                config_snapshot=config_snapshot, proxy_source=proxy_source, fence=fence,
                at_recovery=at_recovery, writeback_diagnostic=writeback_diagnostic,
            )

        if at_recovery is not None and at_recovery.needs_refresh(access_token):
            refreshed = at_recovery.refresh(access_token, reason="token_missing" if not access_token else "token_local_expired")
            if refreshed:
                access_token = refreshed
            else:
                result = {"ok": False, "error": "自动刷新 AT 失败：" + at_recovery.summary.get("error", "认证未完成"),
                          "auto_refresh_at": at_recovery.summary, "checked_at": datetime.now().isoformat(timespec="seconds")}
                _observe_plan_writeback(lambda: db.update_account_plan_check(acc_id=account_id, result=result),
                                        result=result, diagnostic=writeback_diagnostic)
                summary = _plan_result_summary(result)
                reporter.finish(status="failed", message="套餐自动刷新 AT 失败", error=result["error"], result_summary=summary,
                                diagnostic=observe(result, summary, "failed", stage="refresh_token"))
                return result

        from core.proxy.account_routes import acquire_account_proxy
        _checkpoint(operation_context, "套餐查询申请线路前检查取消状态")
        route_kwargs = {
            "account_id": account_id,
            "email": email,
            "purpose": "plan-check",
            "explicit_proxy": proxy,
            "progress_callback": lambda message: reporter.note(message, stage="network"),
        }
        if operation_context is not None:
            route_kwargs["cancel"] = lambda: _checkpoint(operation_context, "套餐查询等待线路时检查取消状态")
        if isinstance(config_snapshot, dict) and "proxy_allow_reuse" in config_snapshot:
            route_kwargs["allow_reuse"] = bool(config_snapshot["proxy_allow_reuse"])
        if isinstance(config_snapshot, dict):
            route_kwargs["reuse_limit"] = int(config_snapshot.get("proxy_reuse_limit", 3))
        selected_source = proxy_source or _snapshot_value(config_snapshot, "route_source")
        if selected_source:
            route_kwargs["source"] = selected_source
        failure_stage = "network"
        reporter.stage("network", "running", "正在申请套餐查询线路")
        account_route = acquire_account_proxy(**route_kwargs)
        from core.accounts.operation_results import own_account_route
        account_route = own_account_route(
            operation_context, account_route, purpose="plan-check", actor_scope="owner_process",
        )
        reporter.resource(
            "resource.acquired",
            message="已选择套餐查询线路",
            stage="network",
            detail=account_route.public_dict(),
        )
        reporter.stage("network", "success", "套餐查询线路已就绪")

        failure_stage = "plan_check"
        reporter.stage("plan_check", "running", "请求 ChatGPT 套餐接口")
        _checkpoint(operation_context, "请求套餐接口前检查取消状态")
        result = _query_account_plan(
            email=email,
            access_token=access_token,
            trigger=trigger,
            proxy=account_route.proxy_url,
            timezone_offset_min=timezone_offset_min,
            config_snapshot=config_snapshot,
            include_checkout=(not str(trigger).startswith("registration")
                              and _payment_methods_enabled(config_snapshot)),
            checkout_country=account_route.public_dict().get("proxy_region") or getattr(account_route, "region", None),
            checkout_checkpoint=lambda message: _checkpoint(operation_context, message),
        )
        if countries == [] and not str(trigger).startswith("registration"):
            result.update(plan_check_countries=[], plan_check_partial=False)
        result.update({
            key: value
            for key, value in account_route.public_dict().items()
            if key not in {"proxy_mode", "network_route", "proxy_used"} or not result.get(key)
        })
        _record_promotion_queries(reporter, result)
        if (at_recovery is not None and result.get("http_status") == 401
                and not at_recovery.summary.get("attempted")):
            from core.accounts.operation_results import AccountRouteCleanup
            if isinstance(account_route, AccountRouteCleanup):
                account_route.record_cleanup_facts({
                    "operation_stage": "plan_before_at_refresh",
                    "completed_steps": [],
                    "observed_steps": [{"step": "plan_check", "ok": bool(result.get("ok")),
                                        "http_status": result.get("http_status"),
                                        "local_business_writeback_confirmed": False}],
                    "unexecuted_steps": ["at_refresh", "plan_recheck"],
                })
            account_route.release(reason=f"plan-check-before-refresh-{account_id}")
            account_route = None
            refreshed = at_recovery.refresh(access_token, reason="token_http_401")
            if refreshed:
                _checkpoint(operation_context)
                reporter.stage("network", "running", "AT 已刷新，重新申请套餐查询线路")
                account_route = acquire_account_proxy(**route_kwargs)
                account_route = own_account_route(
                    operation_context, account_route, purpose="plan-check", actor_scope="owner_process",
                )
                reporter.resource("resource.acquired", message="已领取 AT 刷新后的套餐查询线路", detail=account_route.public_dict())
                reporter.stage("network", "success", "套餐补查线路已就绪")
                reporter.stage("plan_check", "running", "使用新 AT 补查套餐")
                previous_history = result.get("promotion_query_history", [])
                result = _query_account_plan(
                    email=email, access_token=refreshed, trigger=trigger, proxy=account_route.proxy_url,
                    timezone_offset_min=timezone_offset_min, config_snapshot=config_snapshot,
                    include_checkout=_payment_methods_enabled(config_snapshot),
                    checkout_country=account_route.public_dict().get("proxy_region") or getattr(account_route, "region", None),
                    checkout_checkpoint=lambda message: _checkpoint(operation_context, message),
                )
                _record_promotion_queries(reporter, result)
                result["promotion_query_history"] = previous_history + result.get("promotion_query_history", [])
                result.update({key: value for key, value in account_route.public_dict().items() if key != "proxy_url"})
        if at_recovery is not None and at_recovery.summary:
            result["auto_refresh_at"] = at_recovery.summary
        if countries == [] and not str(trigger).startswith("registration"):
            result.update(plan_check_countries=[], plan_check_partial=False)
        if _observe_plan_writeback(lambda: db.update_account_plan_check(acc_id=account_id, result=result),
                                   result=result, diagnostic=writeback_diagnostic):
            _reconcile_extract_payment_after_plan(account_id, result, trigger=trigger)
        _log_plan_result(email, trigger, result)
        task_status = (
            "partial_success" if result.get("ok") and _checkout_summary(result)["checkout_failed_count"]
            else "success" if result.get("ok") else "failed"
        )
        reporter.stage(
            "plan_check", "success" if result.get("ok") else "failed",
            f"套餐查询成功：{_plan_promotion_log_summary(result)}" if result.get("ok") else "套餐查询失败",
            level="INFO" if result.get("ok") else "ERROR",
            detail={
                "http_status": result.get("http_status"),
                "current_plan_type": result.get("current_plan_type"),
                "plus_promo_kind": result.get("plus_promo_kind"),
                "account_promotions": result.get("account_promotions"),
                **({"partial_success": True} if task_status == "partial_success" else {}),
            },
        )
        summary = _plan_result_summary(result)
        reporter.finish(
            status=task_status,
            message=(f"套餐查询成功：{_plan_promotion_log_summary(result)}" + _checkout_message(result))
            if result.get("ok") else "套餐查询失败",
            error=result.get("error") if not result.get("ok") else None,
            result_summary=summary,
            diagnostic=observe(result, summary, task_status),
            route=account_route.public_dict() if account_route is not None else None,
            validation_method="access_token",
        )
        return result
    except account_task_store.OperationLeaseLost:
        # Native lease loss must be fenced by the gateway as request_unknown.
        raise
    except OperationCancelled as exc:
        result = {
            "ok": False,
            "status": "cancelled",
            "checked_at": datetime.now().isoformat(timespec="seconds"),
            "error": str(exc) or "套餐查询任务已取消",
            "cancelled": True,
        }
        if at_recovery is not None and at_recovery.summary:
            result["auto_refresh_at"] = at_recovery.summary
        if multi_country:
            result = _interrupted_country_result(account_id, result, fence=fence)
        try:
            if multi_country:
                plan_countries.save_country_summary(account_id, result, fence=fence)
            else:
                db.update_account_plan_check(acc_id=account_id, result=result)
        except account_task_store.OperationLeaseLost:
            raise
        except (account_task_store.OperationSettlementPending, account_task_store.OperationSettlementConflict, account_task_store.OperationSettlementFenced):
            raise
        except Exception:
            logger.exception("[Plan] 取消状态写回失败: account_id=%s", account_id)
        if preflight_open:
            reporter.note("套餐查询在预检完成前取消", stage="preflight", level="WARNING", detail={"cancelled": True})
        summary = _plan_result_summary(result)
        reporter.finish(status="cancelled", message="套餐查询任务已取消", error=result["error"], result_summary=summary,
                        diagnostic=observe(result, summary, "cancelled", stage=failure_stage))
        return result
    except (account_task_store.OperationSettlementPending, account_task_store.OperationSettlementConflict, account_task_store.OperationSettlementFenced):
        raise
    except Exception as exc:
        result = {
            "ok": False,
            "checked_at": datetime.now().isoformat(timespec="seconds"),
            "error": f"{type(exc).__name__}: {str(exc)[:180]}",
        }
        if at_recovery is not None and at_recovery.summary:
            result["auto_refresh_at"] = at_recovery.summary
        if multi_country:
            result = _interrupted_country_result(account_id, result, fence=fence)
        try:
            if multi_country:
                plan_countries.save_country_summary(account_id, result, fence=fence)
            else:
                db.update_account_plan_check(acc_id=account_id, result=result)
        except account_task_store.OperationLeaseLost:
            raise
        except (account_task_store.OperationSettlementPending, account_task_store.OperationSettlementConflict, account_task_store.OperationSettlementFenced):
            raise
        except Exception:
            logger.exception("[Plan] 写入后台查询异常状态失败: account_id=%s", account_id)
        logger.exception("[Plan] 后台查询异常: %s", email)
        reporter.stage(
            failure_stage, "failed",
            "套餐查询预检失败" if preflight_open else "套餐查询线路申请失败" if failure_stage == "network" else "套餐查询后台执行异常",
            level="ERROR", detail={"error": result["error"]},
        )
        summary = _plan_result_summary(result)
        reporter.finish(
            status="failed",
            message="套餐查询后台执行异常",
            error=result["error"],
            route=account_route.public_dict() if account_route is not None else None,
            validation_method="access_token",
            result_summary=summary,
            diagnostic=observe(result, summary, "failed", stage=failure_stage, exception=exc),
        )
        return result
    finally:
        if account_route is not None:
            from core.accounts.operation_results import AccountRouteCleanup
            if isinstance(account_route, AccountRouteCleanup) and not account_route._cleanup_facts:
                account_route.record_cleanup_facts({
                    "operation_stage": "plan_check_cleanup",
                    "completed_steps": ["plan_check"] if result is not None else [],
                    "observed_steps": [],
                    "unexecuted_steps": ["plan_check"] if result is None else [],
                })
            if result and result.get("proxy_transport_failure") is True:
                account_route.release(reason=f"plan-check-{account_id}", fault=True)
            else:
                account_route.release(reason=f"plan-check-{account_id}")
        if release_queue_slot:
            _QUEUE_SLOTS.release()


def run_account_plan_check_inline(
    *, account_id: int, email: str, access_token: str, trigger: str,
    operation_context, timezone_offset_min: str = "-",
) -> dict:
    """在持有账号租约的父 Run 内查询套餐，只结束套餐子步骤。"""
    account_id = int(account_id)
    if operation_context is None or int(getattr(operation_context, "account_id", 0) or 0) != account_id:
        return {"accepted": False, "error": "套餐核验与父任务账号不匹配"}
    _checkpoint(operation_context, "内联套餐查询前检查父任务状态")
    token = str(access_token or "").strip()
    if not token:
        return {"accepted": False, "error": "账号缺少 access_token"}
    account = db.get_account(account_id)
    if not account:
        return {"accepted": False, "error": "账号不存在"}
    if db.account_is_deactivated(account):
        return {"accepted": False, "deactivated": True, "error": "账号已废号，不能查询套餐"}
    # 提链快照只包含提链配置；套餐国家、超时和重试必须独立捕获。
    snapshot = get_config_snapshot()
    config_snapshot = account_task_store.normalize_config_snapshot(snapshot, allowlist=PLAN_CONFIG_ALLOWLIST)
    from config.countries import normalize_plan_check_countries
    countries = normalize_plan_check_countries(config_snapshot.get("countries", []))
    proxy_source = _country_proxy_source(snapshot)
    if not db.claim_account_plan_check(acc_id=account_id, trigger=trigger):
        return {"accepted": False, "busy": True, "error": "该账号正在查询套餐"}
    diagnostic = {}
    result = _run_plan_check(
        account_id=account_id, email=str(email or "").strip(), access_token=token,
        trigger=str(trigger or "manual"), proxy=None,
        timezone_offset_min=str(timezone_offset_min or "-"),
        task_id=int(operation_context.task_id), operation_context=operation_context,
        finish_operation=False, diagnostic_result=diagnostic, config_snapshot=config_snapshot,
        proxy_source=proxy_source, countries=countries,
    )
    return {"accepted": True, "busy": False, "account_id": account_id,
            "task_id": int(operation_context.task_id), "result": result,
            **({"diagnostic": diagnostic} if diagnostic else {})}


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


def _numeric_batch_id(value: str | int | None) -> int | None:
    try:
        return int(value) if value is not None and str(value).strip().isdigit() else None
    except (TypeError, ValueError):
        return None


def _native_response(submitted: dict, *, account_id: int, email: str, trigger: str) -> dict:
    accepted = bool(submitted.get("accepted"))
    response = {
        "accepted": accepted,
        "busy": bool(submitted.get("busy")) and not accepted,
        "account_id": account_id,
        "email": email,
        "status": submitted.get("status") or ("queued" if accepted else "failed"),
        "trigger": trigger,
        "task_id": submitted.get("task_id"),
        "run_id": submitted.get("run_id"),
        "reused": bool(submitted.get("reused")),
    }
    if submitted.get("error"):
        response["error"] = submitted["error"]
    return response


def _cancel_unclaimed_native_run(run_id: int | None) -> None:
    if not run_id:
        return
    try:
        from core.storage.operations import runtime as operation_runtime_store

        operation_runtime_store.request_run_cancel(int(run_id), reason="账号套餐查询业务状态已被其他请求占用")
    except Exception:
        logger.exception("[Plan] 取消孤立 durable run 失败: run_id=%s", run_id)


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
    from core.bulk_operations.execution import retry_managed
    managed_retry = retry_managed(task)
    if managed_retry is not None:
        return managed_retry
    from core.storage.operations import store
    if account_task_store.operation_is_deactivated(task) or str(task.get("status") or "") in {
        "queued", "running", "cancelling", "settling", "stopping", "waiting",
    }:
        return account_task_store.default_operation_retry(task)
    previous = store.get_run(int(task.get("last_run_id") or 0)) or {}
    previous_data = previous.get("data") or {}
    snapshot = dict(previous_data.get("config_snapshot") or {})
    if "auto_refresh_at_enabled" in snapshot:
        return account_task_store.default_operation_retry(task)
    current = account_task_store.normalize_config_snapshot(get_config_snapshot(), allowlist=PLAN_CONFIG_ALLOWLIST)
    # 仅补本次新增的恢复配置，不替换原国家、支付预检或套餐预算。
    for key in ("auto_refresh_at_enabled", *LIVE_CONFIG_ALLOWLIST):
        if key not in snapshot and key in current:
            snapshot[key] = current[key]
    try:
        run = store.retry_runtime_task(int(task["id"]), trigger="manual_retry",
                                      data={"retry_action": "manual_retry", "config_snapshot": snapshot})
    except (LookupError, ValueError) as exc:
        return {"accepted": False, "busy": False, "error": str(exc)}
    account_task_store.notify_dispatch()
    return {"accepted": True, "busy": False, "reused": False, "task_id": int(task["id"]),
            "run_id": run["id"], "account_id": task.get("account_id"), "status": "queued"}


def register_actions() -> None:
    """Keep plan snapshot retry semantics available to a fresh Web process."""
    account_task_store.register_operation_actions(
        "plan_check", retry_handler=_retry_plan_operation,
        cancel_handler=account_task_store.default_operation_cancel,
        terminate_handler=account_task_store.default_operation_terminate,
    )


def register_operation_handlers() -> bool:
    register = getattr(account_task_store, "register_operation_handler", None)
    if not callable(register):
        return False
    register(
        "plan_check",
        _handle_plan_operation,
        source_systems=("native_operations",),
        config_allowlist=PLAN_CONFIG_ALLOWLIST,
    )
    register_actions()
    return True


def start_dispatcher() -> bool:
    if not register_operation_handlers():
        return False
    starter = getattr(account_task_store, "start_dispatcher", None)
    return bool(starter()) if callable(starter) else False


def _country_proxy_source(snapshot) -> str:
    """历史快照只保留兼容值；新领取统一使用当前代理池来源。"""
    from core.proxy.account_routes import normalize_proxy_source

    values = snapshot.as_dict() if callable(getattr(snapshot, "as_dict", None)) else snapshot
    for key in ("ACCOUNT_PLAN_CHECK_PROXY_MODE", "ACCOUNT_ACTION_PROXY_MODE", "REGISTRATION_PROXY_MODE"):
        try:
            normalize_proxy_source(str((values or {}).get(key) or "registration"))
        except ValueError:
            # 旧快照可能带未来供应商 ID，不能因选路字段阻断重跑；供应商
            # 解析已迁移到池配置，目标国家和原预算仍由同一快照继续使用。
            continue
    return "pool"


def _submit_native_plan(
    *, account_id: int, email: str, trigger: str, timezone_offset_min: str,
    batch_id: str | None, idempotency_key: str | None,
    account_request_key: str | None = None, source_job_id: int | None = None,
) -> dict:
    register_operation_handlers()
    key = str(idempotency_key or "").strip() or None
    source_id = (
        f"maintenance:plan_check:{account_id}:{key}"
        if key else f"maintenance:plan_check:{account_id}:{uuid.uuid4().hex}"
    )
    country_data = {}
    snapshot_kwargs = {"config_snapshot_provider": get_config_snapshot}
    if not str(trigger).startswith("registration"):
        from config.countries import normalize_plan_check_countries
        snapshot = get_config_snapshot()
        values = snapshot.as_dict() if callable(getattr(snapshot, "as_dict", None)) else snapshot
        country_data["countries"] = normalize_plan_check_countries(values.get("PLAN_CHECK_COUNTRIES", []))
        source = _country_proxy_source(snapshot)
        snapshot_kwargs = {"config_snapshot": snapshot}
    else:
        source = _captured_proxy_source("plan-check")
    return account_task_store.submit_durable_operation(
        task_type="plan_check",
        account_id=account_id,
        email=email,
        trigger=trigger,
        source_system="native_operations",
        source_id=source_id,
        idempotency_key=key,
        **({
            "account_request_key": account_request_key,
            "claim_before_create": lambda conn: db.claim_account_plan_check(
                acc_id=account_id, trigger=trigger, conn=conn,
            ),
        } if account_request_key else {}),
        batch_id=_numeric_batch_id(batch_id),
        resource_family="openai_interactive",
        data={
            **country_data,
            "timezone_offset_min": str(timezone_offset_min or "-"),
            # This is a route mode, never a proxy URL.  Capturing the
            # effective source also preserves the legacy registration-mode
            # fallback while preventing a queued Run from changing route
            # halfway through execution.
            "proxy_source": source,
            **({"source_job_id": int(source_job_id)} if source_job_id is not None else {}),
        },
        **snapshot_kwargs,
        config_allowlist=PLAN_CONFIG_ALLOWLIST,
        dispatch=True,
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
    account_id = int(account_id)
    email = str(email or "").strip()
    trigger = str(trigger or "manual")
    access_token = str(access_token or "").strip()
    if not access_token and (str(trigger).startswith("registration") or not bool(getattr(proxy_cfg, "PLAN_CHECK_AUTO_REFRESH_AT_ENABLED", True))):
        return {"accepted": False, "busy": False, "error": "账号缺少 access_token"}
    account = db.get_account(account_id)
    if not account:
        return {"accepted": False, "busy": False, "error": "账号不存在"}
    if db.account_is_deactivated(account):
        return {
            "accepted": False,
            "busy": False,
            "deactivated": True,
            "error": "账号已废号，不能查询套餐",
        }
    claimed = False
    key = str(idempotency_key or "").strip() or None
    if not key and not account_request_key:
        if not db.claim_account_plan_check(acc_id=account_id, trigger=trigger):
            return {"accepted": False, "busy": True, "error": "该账号正在查询套餐"}
        claimed = True
    try:
        submitted = _submit_native_plan(
            account_id=account_id, email=email, trigger=trigger,
            timezone_offset_min=str(timezone_offset_min or "-"),
            batch_id=batch_id, idempotency_key=key,
            **({"account_request_key": account_request_key} if account_request_key else {}),
            source_job_id=source_job_id,
        )
    except Exception as exc:
        error = f"套餐查询任务持久化失败: {type(exc).__name__}: {str(exc)[:300]}"
        if claimed:
            db.update_account_plan_check(acc_id=account_id, result={"ok": False, "error": error})
        return {"accepted": False, "busy": False, "error": error}
    if not submitted.get("accepted"):
        return _native_response(submitted, account_id=account_id, email=email, trigger=trigger)
    if key and not account_request_key and not submitted.get("reused"):
        if not db.claim_account_plan_check(acc_id=account_id, trigger=trigger):
            _cancel_unclaimed_native_run(submitted.get("run_id"))
            return {
                "accepted": False, "busy": True, "account_id": account_id,
                "email": email, "task_id": submitted.get("task_id"),
                "run_id": submitted.get("run_id"), "error": "该账号正在查询套餐",
            }
    return _native_response(submitted, account_id=account_id, email=email, trigger=trigger)


def queue_settings() -> dict:
    return {
        "workers": configured_workers(),
        "registration_workers": _WORKERS,
        "queue_limit": _QUEUE_LIMIT,
        "min_interval": _float_setting("PLAN_CHECK_MIN_INTERVAL", 0.4, 0.0, 30.0),
        "jitter": _float_setting("PLAN_CHECK_JITTER", 0.3, 0.0, 30.0),
    }


register_actions()
