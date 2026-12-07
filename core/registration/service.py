# -*- coding: utf-8 -*-
"""
注册任务服务层：
    - PostgreSQL 保存排队任务，获准后才执行 run_registration
    - 所有入口共用部署、驱动和批次许可
    - 每个任务保留独立的 Run 日志

使用：
    submit_registration(email_source="outlook", count=5)
    → 持久化 5 个任务并唤醒调度，立即返回 [job_dict, ...]
"""
import json
import logging
import os
import re
import threading
import time
import uuid
from contextlib import ExitStack, contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any

from config.operation_drivers import (
    operation_driver_aliases,
    operation_driver_options,
    registration_codex_driver,
)
from config.registration_drivers import get_registration_driver
from core.codex import retry_service as codex_retry_service
from core import db
from core.operations import run_log as task_run_log
from core.operations import task_gateway as account_task_store
from core.operations.executor import AccountOperationExecutor
from core.registration.postprocess import summarize_postprocess, decide_recovery
from core.registration.driver_selection import REGISTRATION_DRIVERS, normalize_registration_driver
from core.registration.admission import mark_execution_state
from core.email.remail.client import RemailOrderUncertain
from core.operations.errors import REGISTRATION_REQUEST_UNKNOWN_CAUSE_CODES

if TYPE_CHECKING:
    from core.storage.registration.bulk_retry import RetryAdmission
    from core.storage.registration.retry_followups import RetryFollowup

logger = logging.getLogger('core.registration_service')

# workers 只保留批次默认值，执行承载与业务许可分别管理。
_DEFAULT_MAX_WORKERS = 4
_MIN_MAX_WORKERS = 1
_executor: AccountOperationExecutor | None = None
_executor_workers = _DEFAULT_MAX_WORKERS
_executor_lock = threading.RLock()
_DISPATCH_LOCK = threading.RLock()
_DISPATCH_PASS_LOCK = threading.Lock()
_DISPATCH_STOP = threading.Event()
_DISPATCH_WAKE = threading.Event()
_DISPATCH_THREAD: threading.Thread | None = None
_DISPATCHING_JOBS: dict[int, dict] = {}
_DISPATCH_INTERVAL = 0.5
# 周期收口轮转历史候选，避免长期缺项或旧代次占住每轮前几条。
_COMPLETED_ACCOUNT_TASKS_CURSOR: tuple[int, int] = (0, 0)

_STOP_EVENTS: dict[int, threading.Event] = {}
_ACTIVE_JOBS: set[int] = set()
_STOP_LOCK = threading.Lock()
_THREAD_CTX = threading.local()


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def registration_driver_choices() -> list[dict[str, str]]:
    """返回注册页使用的 canonical driver 名称和标签。"""
    return [
        {"value": value, "label": label, "description": get_registration_driver(value).description}
        for value, label in operation_driver_options("registration")
    ]


def configured_registration_driver() -> str:
    """读取并归一化全局默认 driver，兼容历史别名。"""
    from config import roxybrowser as roxy_cfg

    raw = str(getattr(roxy_cfg, "REGISTRATION_DRIVER", "roxy") or "roxy").strip().lower()
    return normalize_registration_driver(raw)


def validate_registration_driver(value: object) -> str:
    """校验注册批次显式选择的 canonical driver。"""
    driver = str(value or "").strip().lower()
    if driver not in REGISTRATION_DRIVERS:
        raise ValueError("registration_driver 只能是 protocol_oss_2、roxy 或 sentinel_rs")
    return driver


def codex_driver_for_registration(options: dict | None = None) -> str:
    """按注册任务快照解析当前支持的 Codex OAuth 驱动。"""
    from config import codex as codex_cfg

    values = options if isinstance(options, dict) else {}
    driver = str(
        values.get("codex_driver")
        or getattr(codex_cfg, "CODEX_OAUTH_DRIVER", "same_as_registration")
        or "same_as_registration"
    ).strip().lower()
    if driver == "same_as_registration":
        registration_driver = str(
            values.get("registration_driver") or configured_registration_driver()
        ).strip().lower()
        registration_driver = normalize_registration_driver(registration_driver)
        driver = registration_codex_driver(registration_driver)
    driver = operation_driver_aliases("codex_oauth").get(driver, driver)
    if driver not in {"protocol", "roxy"}:
        raise ValueError(f"注册后的 Codex OAuth 不支持 driver {driver}")
    return driver


def _apply_registration_driver_snapshot(snapshot: dict[str, object], driver: str) -> dict[str, object]:
    """把所选注册驱动及其固有认证要求写入任务快照。"""
    canonical = normalize_registration_driver(driver)
    snapshot["registration_driver"] = canonical
    if canonical in REGISTRATION_DRIVERS and get_registration_driver(canonical).password_required:
        snapshot["password_enabled"] = True
        snapshot["password_mode"] = "password"
    if canonical == "sentinel_rs":
        # Rust 内核没有套餐/优惠查询；不要为它安排 Python 套餐检查。
        snapshot["plan_check_enabled"] = False
    return snapshot


def _normalize_proxy_wait_timeout(value: int | float | None) -> int:
    """Batch-level proxy wait budget; 0 means wait indefinitely."""
    if value is None:
        return 600
    try:
        seconds = int(float(value))
    except (TypeError, ValueError):
        return 600
    return max(0, min(86400, seconds))


def _job_proxy_wait_timeout(job: dict | None) -> int:
    snapshot = job.get("config_snapshot") if isinstance(job, dict) else None
    if not isinstance(snapshot, dict):
        data = job.get("data") if isinstance(job, dict) else None
        snapshot = data.get("config_snapshot") if isinstance(data, dict) else None
    if not isinstance(snapshot, dict):
        return 600
    return _normalize_proxy_wait_timeout(snapshot.get("proxy_wait_timeout"))


def registration_config_snapshot(proxy_wait_timeout: int | float | None = None) -> dict[str, object]:
    """Return the non-sensitive registration choices captured per job.

    A registration task must keep the choices it was submitted with even if
    the WebUI configuration is changed while the worker is running.
    """
    from config import codex as codex_cfg
    from config import register as register_cfg
    from config import roxybrowser as roxy_cfg
    from config import twofa as twofa_cfg
    from core.email.derivation import policy_snapshot

    auth_mode = "password"
    registration_driver = str(getattr(roxy_cfg, "REGISTRATION_DRIVER", "roxy") or "roxy").strip().lower()
    registration_countries = _registration_countries_from_config()
    snapshot = {
        "registration_driver": registration_driver,
        # 注册国家在入队时冻结；每个任务从候选中随机取一个国家，worker 只按
        # 该国家向统一池领取，不受代理池默认国家或排队期间配置修改的影响。
        "proxy_country": registration_countries[0],
        "proxy_countries": registration_countries,
        "password_enabled": auth_mode == "password",
        "password_mode": auth_mode,
        "twofa_enabled": bool(getattr(twofa_cfg, "ENABLE_2FA", False)),
        # Store the public normalized mode in the job snapshot.  Older .env
        # values such as protocol_direct remain accepted by config.twofa but
        # must not leak into downstream registration validators.
        "twofa_driver": twofa_cfg.get_twofa_mode(),
        "codex_enabled": bool(getattr(codex_cfg, "ENABLE_CODEX_AUTO", False)),
        "codex_driver": str(getattr(codex_cfg, "CODEX_OAUTH_DRIVER", "same_as_registration") or "same_as_registration").strip().lower(),
        "plan_check_enabled": bool(getattr(register_cfg, "REGISTRATION_PLAN_CHECK_ENABLED", True)),
        "proxy_wait_timeout": _normalize_proxy_wait_timeout(proxy_wait_timeout),
        "email_derivation": policy_snapshot(),
    }
    return _apply_registration_driver_snapshot(snapshot, registration_driver)


def registration_deployment_unavailable(options: dict | None = None) -> dict | None:
    """在创建任务或领取资源前检查本次注册及启用的后处理能力。"""
    from config.deployment import browser_enabled
    from core.runtime.capabilities import browser_operation_unavailable

    if browser_enabled():
        return None
    from config import codex as codex_cfg, twofa as twofa_cfg

    snapshot = options if isinstance(options, dict) else registration_config_snapshot()
    unavailable = browser_operation_unavailable(
        normalize_registration_driver(snapshot.get("registration_driver") or configured_registration_driver()),
    )
    if unavailable:
        return unavailable
    if bool(snapshot.get("twofa_enabled", twofa_cfg.ENABLE_2FA)):
        unavailable = browser_operation_unavailable(twofa_cfg.get_twofa_driver_for_options(snapshot))
        if unavailable:
            return unavailable
    if bool(snapshot.get("codex_enabled", codex_cfg.ENABLE_CODEX_AUTO)):
        return browser_operation_unavailable(codex_driver_for_registration(snapshot))
    return None


def require_registration_deployment(options: dict | None = None) -> None:
    """共用 Web/CLI 准入错误，拒绝时尚未创建任务或占用邮箱。"""
    unavailable = registration_deployment_unavailable(options)
    if unavailable:
        from core.runtime.capabilities import BrowserUnavailableError

        raise BrowserUnavailableError(unavailable["error"])


def _normalize_registration_country(value: object) -> str:
    """归一化一个历史任务中可能保存的出口国家。"""
    country = str(value or "").strip().upper()
    if not country:
        return ""
    try:
        from config.countries import ISO_3166_ALPHA2

        return country if country in ISO_3166_ALPHA2 else ""
    except Exception:
        # 配置/测试兼容入口不应因为国家目录不可用而阻断重跑；两位字母
        # 仍是旧任务实际出口字段可安全恢复的最小格式。
        return country if len(country) == 2 and country.isalpha() else ""


def _registration_countries_from_config() -> list[str]:
    """解析「注册国家」多选配置，保持顺序并去重。

    配置保存为逗号分隔的 ISO 两位国家码；单个值仍兼容。无效项直接拒绝，
    避免任务悄悄落到错误的出口国家。
    """
    from config import register as register_cfg

    raw = str(getattr(register_cfg, "REGISTRATION_COUNTRY", "") or "")
    countries: list[str] = []
    for part in re.split(r"[,，\s]+", raw):
        if not part.strip():
            continue
        country = _normalize_registration_country(part)
        if not country:
            raise ValueError("请在注册主链路选择有效的注册国家")
        if country not in countries:
            countries.append(country)
    if not countries:
        raise ValueError("请在注册主链路选择有效的注册国家")
    return countries


def _snapshot_registration_country(snapshot: object) -> str:
    if not isinstance(snapshot, dict):
        return ""
    # proxy_country 是当前快照字段；其余名称只为兼容早期实验快照，不能
    # 覆盖已经存在的当前字段。
    for key in ("proxy_country", "registration_proxy_country", "country"):
        country = _normalize_registration_country(snapshot.get(key))
        if country:
            return country
    # 多选配置冻结的候选列表只作兜底；正常任务都会带上入队时随机选中的
    # proxy_country。
    countries = snapshot.get("proxy_countries")
    if isinstance(countries, (list, tuple)):
        for item in countries:
            country = _normalize_registration_country(item)
            if country:
                return country
    return ""


def _historical_registration_country(job: dict | None) -> str:
    """从旧任务记录恢复实际出口国家，不读取当前配置。"""
    if not isinstance(job, dict):
        return ""
    containers: list[dict] = [job]
    raw_data = job.get("data")
    if isinstance(raw_data, dict):
        containers.append(raw_data)
        for key in ("result", "route", "proxy", "proxy_info", "network"):
            nested = raw_data.get(key)
            if isinstance(nested, dict):
                containers.append(nested)
    # proxy_region 是当前任务字段；exitcountry 等名称覆盖历史导出/供应商
    # 结果字段。按实际出口优先于旧配置字段，避免把旧 provider/source 当成
    # 国家选择。
    for container in containers:
        for key in (
            "proxy_region",
            "exitcountry",
            "exit_country",
            "proxy_exit_country",
            "proxy_country",
            "proxy_country_code",
        ):
            country = _normalize_registration_country(container.get(key))
            if country:
                return country
    return ""


def _registration_proxy_country_for_job(job: dict | None) -> str:
    """返回注册任务领取代理时应使用的冻结国家。

    新任务由 config_snapshot.proxy_country 固定国家。历史任务没有该字段时
    先恢复已经记录的实际线路国家，最后才使用当前注册国家。
    """
    snapshot = None
    if isinstance(job, dict):
        snapshot = job.get("config_snapshot")
        if not isinstance(snapshot, dict):
            raw_data = job.get("data")
            if isinstance(raw_data, dict):
                snapshot = raw_data.get("config_snapshot")
    country = _snapshot_registration_country(snapshot)
    if country:
        return country
    country = _historical_registration_country(job)
    if country:
        return country
    return _registration_countries_from_config()[0]


def registration_options_for_job(job: dict | None) -> dict[str, object]:
    """Read a job snapshot, falling back to current config for old jobs."""
    if isinstance(job, dict):
        snapshot = job.get("config_snapshot")
        if isinstance(snapshot, dict):
            options = dict(snapshot)
            # 旧任务的快照可能没有国家，但已有任务行记录实际出口；将该
            # 事实带入重跑子任务，避免重跑时误跟随新的池默认国家。
            if not _snapshot_registration_country(options):
                options["proxy_country"] = _registration_proxy_country_for_job(job)
            return _apply_registration_driver_snapshot(options, str(options.get("registration_driver") or configured_registration_driver()))
        raw_data = job.get("data")
        if isinstance(raw_data, dict) and isinstance(raw_data.get("config_snapshot"), dict):
            options = dict(raw_data["config_snapshot"])
            if not _snapshot_registration_country(options):
                options["proxy_country"] = _registration_proxy_country_for_job(job)
            return _apply_registration_driver_snapshot(options, str(options.get("registration_driver") or configured_registration_driver()))
    options = registration_config_snapshot()
    if isinstance(job, dict):
        options["proxy_country"] = _registration_proxy_country_for_job(job)
    return _apply_registration_driver_snapshot(options, str(options.get("registration_driver") or configured_registration_driver()))


# Workflow B owns these facts.  This adapter only translates the existing job
# progress vocabulary into one-way checkpoints; it never creates a parallel
# state store or guesses an Attempt from an email address.
_PROGRESS_CHECKPOINTS = {
    ("email", "success"): "email_claimed",
    ("auth_redirect", "running"): "auth_started",
    ("auth_redirect", "success"): "auth_started",
    # running 只表示进入密码阶段；密码输入完成后的 prepared/started 事实由
    # password_auth 的回调持久化。这里提前推进到 request_started 会把“页面已
    # 进入”误报成“请求已发出”。
    ("password", "running"): "auth_started",
    ("password", "success"): "password_confirmed",
    ("login_password", "running"): "auth_started",
    ("login_password", "success"): "password_confirmed",
    ("email_otp", "running"): "otp_started",
    ("email_otp", "success"): "otp_confirmed",
    ("profile", "running"): "account_request_started",
    ("profile", "success"): "account_confirmed",
    ("token", "success"): "token_obtained",
}


class StopRequested(RuntimeError):
    """用户手动停止注册任务。"""


def _activate_job(job_id: int) -> None:
    _THREAD_CTX.job_id = int(job_id)
    _THREAD_CTX.debug_token = None
    # A worker thread can be reused by the executor.  Never leak a previous
    # registration's Attempt/Run identifiers into the next task.
    _THREAD_CTX.attempt_id = None
    _THREAD_CTX.run_id = None
    _THREAD_CTX.operation_run_id = None
    _THREAD_CTX.execution_id = None
    _THREAD_CTX.route_attempt_no = None
    _THREAD_CTX.step_instances = {}
    _THREAD_CTX.progress_context = None
    try:
        from core.registration import debug as registration_debug

        debug_job = db.get_job(int(job_id)) or {}
        _THREAD_CTX.debug_token = registration_debug.activate_for_job(debug_job)
    except Exception:
        logger.exception("[Job %s] 启动注册调试记录器失败；注册流程继续执行", job_id)
    try:
        from core.sms import provider as sms_provider

        job = db.get_job(int(job_id)) or {}
        sms_provider.set_sms_batch_context(str(job.get("batch_id") or f"job-{job_id}"))
    except Exception:
        logger.exception("[Job %s] 设置接码批次上下文失败", job_id)
    with _STOP_LOCK:
        _STOP_EVENTS.setdefault(int(job_id), threading.Event())
        _ACTIVE_JOBS.add(int(job_id))


def _deactivate_job(job_id: int) -> None:
    mark_execution_state("cleaning")
    try:
        from core.registration import debug as registration_debug

        final_job = db.get_job(int(job_id)) or {}
        registration_debug.deactivate_for_job(
            getattr(_THREAD_CTX, "debug_token", None),
            status=str(final_job.get("status") or ""),
        )
    except Exception:
        logger.exception("[Job %s] 收口注册调试记录器失败", job_id)
    with _STOP_LOCK:
        _STOP_EVENTS.pop(int(job_id), None)
        _ACTIVE_JOBS.discard(int(job_id))
    try:
        delattr(_THREAD_CTX, "job_id")
    except Exception:
        pass
    try:
        delattr(_THREAD_CTX, "debug_token")
    except Exception:
        pass
    for attr in ("attempt_id", "run_id", "operation_run_id", "execution_id", "route_attempt_no", "step_instances", "progress_context"):
        try:
            delattr(_THREAD_CTX, attr)
        except Exception:
            pass
    try:
        from core.sms import provider as sms_provider

        sms_provider.clear_sms_batch_context()
    except Exception:
        pass
    task_run_log.clear_current_context()


def is_job_worker_active(job_id: int) -> bool:
    """确认当前进程的原任务 worker 是否尚未完成收口。"""
    with _STOP_LOCK:
        return int(job_id) in _ACTIVE_JOBS


def is_stop_requested(job_id: int | None = None) -> bool:
    if job_id is None:
        job_id = getattr(_THREAD_CTX, "job_id", None)
    if not job_id:
        return False
    with _STOP_LOCK:
        ev = _STOP_EVENTS.get(int(job_id))
        if ev and ev.is_set():
            return True
    job = db.get_job(int(job_id))
    return bool(job and job.get("status") in ("stopping", "stopped", "cancelled"))


def check_stop_requested() -> None:
    job_id = getattr(_THREAD_CTX, "job_id", None)
    if is_stop_requested(job_id):
        raise StopRequested(f"任务 #{job_id} 已被用户手动停止")


def _ensure_registration_run_context(job: dict | None) -> dict | None:
    """Bind the current worker to B's Attempt/Run when the job carries it.

    Older unit tests and CLI callers use lightweight job dictionaries without
    ``attempt_id``.  Those callers retain the old behavior and do not trigger a
    database import.  Real jobs created by ``core.storage.registration.jobs`` always carry
    the field and therefore get durable lifecycle facts.
    """
    if not isinstance(job, dict) or "attempt_id" not in job:
        return None
    job_id = getattr(_THREAD_CTX, "job_id", None)
    if not job_id:
        return None
    try:
        from core.storage import registration

        attempt_id = job.get("attempt_id")
        attempt = (
            registration.get_attempt(int(attempt_id))
            if attempt_id is not None
            else registration.ensure_attempt_for_job(int(job_id))
        )
        if not attempt:
            attempt = registration.ensure_attempt_for_job(int(job_id))
        attempt_id = int(attempt["id"])
        execution_id = str(job.get("execution_id") or uuid.uuid4())
        run = registration.start_run(
            attempt_id,
            job_id=int(job_id),
            action_type=str(job.get("job_type") or job.get("action_type") or "registration"),
            execution_id=execution_id,
            worker_pid=os.getpid(),
            initial_status="running",
            started_at=datetime.now().astimezone(),
        )
        _THREAD_CTX.attempt_id = attempt_id
        _THREAD_CTX.run_id = int(run["id"]) if run.get("id") is not None else None
        _THREAD_CTX.execution_id = execution_id
        context = {"attempt_id": attempt_id, "run_id": getattr(_THREAD_CTX, "run_id", None), "execution_id": execution_id}
        try:
            from core.registration import debug as registration_debug

            registration_debug.update_current_context(**context)
        except Exception:
            logger.exception("[Job %s] 同步注册调试上下文失败；注册流程继续执行", job_id)
        return context
    except Exception:
        # Storage availability must not turn compatibility/test jobs into a
        # second failure path.  The job's legacy lifecycle remains authoritative
        # until the next worker/recovery pass can persist the B facts.
        logger.exception("[Job %s] 绑定 RegistrationAttempt/Run 失败，沿用旧任务生命周期", job_id)
        return None


def _bind_progress_route_context(route_attempt_no: int | None) -> None:
    """固定当前线路上下文，并在换线时丢弃旧阶段实例。"""
    try:
        route_no = max(1, int(route_attempt_no or 1))
    except (TypeError, ValueError):
        route_no = 1
    previous = getattr(_THREAD_CTX, "route_attempt_no", None)
    if previous is not None and int(previous) != route_no:
        _THREAD_CTX.step_instances = {}
    _THREAD_CTX.route_attempt_no = route_no
    if not isinstance(getattr(_THREAD_CTX, "step_instances", None), dict):
        _THREAD_CTX.step_instances = {}
    _THREAD_CTX.progress_context = {
        "route_attempt_no": route_no,
        "operation_run_id": getattr(_THREAD_CTX, "operation_run_id", None),
    }


def _progress_step_instance(stage: str, state: str) -> str:
    """同一阶段生命周期复用实例，重新进入阶段才创建新实例。"""
    stage_key = str(stage or "event").strip().lower()
    state_key = str(state or "running").strip().lower()
    instances = getattr(_THREAD_CTX, "step_instances", None)
    if not isinstance(instances, dict):
        instances = {}
        _THREAD_CTX.step_instances = instances
    current = instances.get(stage_key)
    terminal_states = {"success", "failed", "skipped", "stopped"}
    if not current or (state_key == "running" and current.get("state") in terminal_states):
        current = {"id": uuid.uuid4().hex, "state": state_key}
        instances[stage_key] = current
    else:
        current["state"] = state_key
    return str(current["id"])


def _persist_job_progress(
    job_id: int,
    stage: str,
    state: str = "running",
    detail: str | None = None,
    *,
    route_attempt_no: int | None = None,
    operation_run_id: int | None = None,
    step_instance_id: str | None = None,
) -> None:
    """统一把不可变 Run/线路/步骤实例上下文写入进度事件。"""
    fixed_context = getattr(_THREAD_CTX, "progress_context", None)
    fixed_context = fixed_context if isinstance(fixed_context, dict) else {}
    route_no = route_attempt_no if route_attempt_no is not None else fixed_context.get("route_attempt_no")
    if route_no is None:
        route_no = getattr(_THREAD_CTX, "route_attempt_no", None)
    operation_run_id = operation_run_id if operation_run_id is not None else fixed_context.get("operation_run_id")
    if operation_run_id is None:
        operation_run_id = getattr(_THREAD_CTX, "operation_run_id", None)
    if route_no is None:
        db.update_job_progress(int(job_id), stage, state=state, detail=detail)
        return
    step_instance_id = step_instance_id or _progress_step_instance(stage, state)
    db.update_job_progress(
        int(job_id), stage, state=state, detail=detail,
        route_attempt_no=int(route_no), step_instance_id=step_instance_id,
        operation_run_id=operation_run_id,
    )


def _advance_registration_checkpoint(stage: str, state: str, detail: str | None = None) -> None:
    attempt_id = getattr(_THREAD_CTX, "attempt_id", None)
    if attempt_id is None:
        return
    checkpoint = _PROGRESS_CHECKPOINTS.get((str(stage or "").strip().lower(), str(state or "").strip().lower()))
    if checkpoint is None:
        return
    try:
        from core.storage import registration

        registration.advance_checkpoint(
            int(attempt_id),
            checkpoint,
            run_id=getattr(_THREAD_CTX, "run_id", None),
            job_id=getattr(_THREAD_CTX, "job_id", None),
            execution_id=getattr(_THREAD_CTX, "execution_id", None),
            message=detail,
        )
    except Exception:
        # Checkpoint writes are additive audit facts.  A transient storage
        # outage should be visible in logs but cannot erase the legacy task.
        logger.exception("[Job %s] 写入 Registration checkpoint 失败: %s/%s", getattr(_THREAD_CTX, "job_id", None), stage, state)


def _registration_request_unknown_facts(result: dict | None) -> dict[str, object]:
    """只保存固定原因码、明确响应布尔值及安全的失败诊断。"""
    from core.operations.errors import safe_registration_diagnostics
    from core.registration.route_recovery import safe_registration_recovery_audit

    facts: dict[str, object] = {"outcome": "request_unknown"}
    if not isinstance(result, dict):
        return facts
    cause_code = result.get("cause_code")
    if isinstance(cause_code, str) and cause_code in REGISTRATION_REQUEST_UNKNOWN_CAUSE_CODES:
        facts["cause_code"] = cause_code
    if type(result.get("register_response_confirmed")) is bool:
        facts["register_response_confirmed"] = result["register_response_confirmed"]
    diagnostics = safe_registration_diagnostics(result.get("registration_diagnostics"))
    if diagnostics:
        facts["registration_diagnostics"] = diagnostics
    if result.get("route_recovery_blocked") is True:
        facts["route_recovery_blocked"] = True
    audit = safe_registration_recovery_audit(result.get("registration_recovery_audit"))
    if audit:
        facts["registration_recovery_audit"] = audit
    return facts


def _mark_registration_request_unknown(message: str, *, facts: dict[str, object] | None = None) -> None:
    """Persist an ambiguous password submit without allowing a fresh registration."""
    attempt_id = getattr(_THREAD_CTX, "attempt_id", None)
    if attempt_id is None:
        return
    try:
        from core.storage import registration

        safe_facts = _registration_request_unknown_facts(facts)
        registration.mark_request_unknown(
            int(attempt_id),
            target="identity",
            identity_response_confirmed=safe_facts.get("register_response_confirmed") is True,
            run_id=getattr(_THREAD_CTX, "run_id", None),
            job_id=getattr(_THREAD_CTX, "job_id", None),
            execution_id=getattr(_THREAD_CTX, "execution_id", None),
            message=str(message or "密码提交结果待确认")[:1000],
            detail={"next_action": "reconcile_session", **safe_facts},
        )
    except Exception:
        logger.exception("[Job %s] 写入密码提交 request_unknown 失败", getattr(_THREAD_CTX, "job_id", None))


def _mark_registration_manual_reconcile(message: str, *, detail: dict | None = None) -> None:
    """Persist a remote-existing/ambiguous registration for operator reconciliation."""
    attempt_id = getattr(_THREAD_CTX, "attempt_id", None)
    if attempt_id is None:
        return
    try:
        from core.storage import registration

        registration.mark_manual_reconcile(
            int(attempt_id),
            run_id=getattr(_THREAD_CTX, "run_id", None),
            job_id=getattr(_THREAD_CTX, "job_id", None),
            execution_id=getattr(_THREAD_CTX, "execution_id", None),
            message=str(message or "远端账号需要人工对账")[:1000],
            detail=detail or {"next_action": "account_reconcile"},
        )
    except Exception:
        logger.exception("[Job %s] 写入 manual_reconcile 失败", getattr(_THREAD_CTX, "job_id", None))


def registration_result_status(result: dict | None) -> str:
    """注册未确认完成一律按失败收口，远端未知事实另存于 Attempt。"""
    if not isinstance(result, dict):
        return "failed"
    if "core_persisted" in result:
        # 待验证账号也有 account_id，浏览器拿到的 Token 仍可能只在内存中。
        # 新驱动必须明确确认核心落库，不能用这两个字段推断持久化成功。
        return "success" if (
            result.get("core_persisted") is True
            and result.get("account_id")
            and not result.get("registration_pending")
        ) else "failed"
    # 兼容尚未提供明确落库事实的外部驱动与历史结果。
    if not result.get("registration_pending") and result.get("account_id") and str(result.get("access_token") or "").strip():
        return "success"
    if result.get("manual_reconcile") or result.get("request_unknown") or result.get("registration_pending"):
        return "failed"
    return "success" if result.get("success") or result.get("registration_success") else "failed"


def _persisted_result_error(result: dict | None, message: object) -> str:
    """Keep a driver's stable error code visible to the task projection.

    Legacy jobs persist one error string while the driver returns structured
    fields.  Prefixing the safe code lets the unified operation projection
    classify the task consistently without storing page bodies or credentials.
    """
    text = str(message or "").strip()
    code = str((result or {}).get("error_code") or "").strip() if isinstance(result, dict) else ""
    if not code and isinstance(result, dict) and result.get("request_unknown"):
        code = "request_unknown"
    if code and code.casefold() not in text.casefold():
        text = f"{code}: {text}" if text else code
    return text[:500]


def _confirmed_postprocess_email_unusable(result: dict | None) -> dict | None:
    """只接受 OAuth 明确返回的永久失效标志，不能从普通失败文案推断。"""
    if not isinstance(result, dict):
        return None
    candidates = (result, result.get("codex"))
    for candidate in candidates:
        if isinstance(candidate, dict) and candidate.get("email_permanently_unusable") is True:
            return candidate
    return None


def _finish_registration_run(
    status: str, *, error_message: str | None = None, result_summary: dict | None = None,
    diagnostic_result=None, diagnostic_driver: str | None = None,
    diagnostic_error: Exception | None = None, route_attempt_no: int | None = None,
) -> None:
    run_id = getattr(_THREAD_CTX, "run_id", None)
    if run_id is None:
        return
    from core.registration.failure_diagnostics import collect_terminal_diagnostic

    summary = result_summary or {}
    observation, marker = collect_terminal_diagnostic(
        diagnostic_result if diagnostic_result is not None else summary,
        status=status, driver=diagnostic_driver, error=diagnostic_error, route_attempt_no=route_attempt_no,
    )
    if marker is not None:
        summary = {**summary, "registration_diagnostic_source": marker}
    try:
        from core.storage import registration

        finished = registration.finish_run(
            int(run_id),
            status=str(status or "failed"),
            error_code="request_unknown" if status == "request_unknown" else None,
            error_message=error_message,
            result_summary=summary,
        )
    except Exception:
        logger.exception("[Job %s] 收口 RegistrationRun 失败: run_id=%s", getattr(_THREAD_CTX, "job_id", None), run_id)
        return
    # 旧 job 先终态化，RegistrationRun 后收口；再同步一次才能把安全原因
    # 带到统一任务中心的当前任务与历史 Run。
    job_id = getattr(_THREAD_CTX, "job_id", None)
    if job_id is not None:
        try:
            from core import operation_task_store

            operation_task_store.sync_registration_job(int(job_id))
        except Exception:
            logger.exception("[Job %s] 同步 RegistrationRun 原因到任务中心失败", job_id)
        if observation is not None and isinstance(finished, dict):
            expected_source = {key: finished.get(key) for key in (
                "id", "job_id", "attempt_id", "execution_id", "status", "result_summary",
            )}
            try:
                operation_task_store.refresh_registration_diagnostic(
                    int(job_id), diagnostic=observation,
                    expected_registration_run={**expected_source, "source": marker},
                )
            except Exception as error:
                logger.warning("[Job %s] 写入注册终态规范诊断失败：%s", job_id, type(error).__name__)


def _mark_registration_result(result: dict | None) -> None:
    """Advance Attempt after a driver result without changing legacy status rules."""
    attempt_id = getattr(_THREAD_CTX, "attempt_id", None)
    if attempt_id is None or not isinstance(result, dict):
        return
    checkpoint = "completed" if result.get("postprocess_success") and not result.get("next_actions") else "postprocessing"
    try:
        from core.storage import registration

        registration.advance_checkpoint(
            int(attempt_id),
            checkpoint,
            run_id=getattr(_THREAD_CTX, "run_id", None),
            job_id=getattr(_THREAD_CTX, "job_id", None),
            execution_id=getattr(_THREAD_CTX, "execution_id", None),
            message="注册核心与后处理结果已记录" if checkpoint == "completed" else "注册核心成功，仍有后处理动作",
            detail={
                "next_actions": result.get("next_actions") or [],
                "account_readiness": result.get("account_readiness"),
            },
            target_status="completed" if checkpoint == "completed" else "account_available",
        )
    except Exception:
        logger.exception("[Job %s] 写入注册结果 checkpoint 失败", getattr(_THREAD_CTX, "job_id", None))


def registration_fact_context() -> dict[str, int | str | None]:
    """Expose the current B identifiers to registration drivers."""
    return {
        "attempt_id": getattr(_THREAD_CTX, "attempt_id", None),
        "run_id": getattr(_THREAD_CTX, "run_id", None),
        "execution_id": getattr(_THREAD_CTX, "execution_id", None),
        "job_id": getattr(_THREAD_CTX, "job_id", None),
    }


def bind_registration_email(
    email: str,
    *,
    email_source: str | None = None,
    root_job_id: int | None = None,
) -> None:
    """Refresh B's Attempt email snapshot after the provider lease is claimed."""
    attempt_id = getattr(_THREAD_CTX, "attempt_id", None)
    job_id = getattr(_THREAD_CTX, "job_id", None)
    address = str(email or "").strip()
    if attempt_id is None or not job_id or not address:
        return
    try:
        from core.storage import registration

        # ``create_attempt`` is idempotent for the original root job. 重跑子任务
        # 必须继续写回同一个 Attempt，不能各自声明一份邮箱租约。
        root_id = int(root_job_id or job_id)
        from core.email.derivation import find_binding

        binding = find_binding(address)
        lease_data = {"email_lease_id": f"root:{root_id}:{address.lower()}"}
        if binding is not None:
            lease_data.update(email_lease_id=f"allocation:{binding['id']}", email_address_id=int(binding["id"]))
        registration.create_attempt(
            address,
            email_source=email_source,
            root_job_id=root_id,
            data=lease_data,
        )
    except Exception:
        logger.exception("[Job %s] 绑定 Attempt 邮箱租约快照失败", job_id)


def persist_registration_core(
    *,
    email: str,
    access_token: str,
    totp_secret: str | None = None,
    extra: dict | None = None,
    chatgpt_session: dict | None = None,
    email_source: str | None = None,
    proxy_used: str | None = None,
) -> int:
    """Save the core account and mirror it into B's Attempt atomically where available."""
    from core.accounts.export import persist_account_core

    attempt_id = getattr(_THREAD_CTX, "attempt_id", None)
    recovered_core = None
    if attempt_id is not None:
        from core.storage import registration

        attempt = registration.get_attempt(int(attempt_id)) or {}
        if attempt.get("checkpoint") in {"failed", "manual_reconcile"} or getattr(_THREAD_CTX, "execution_id", None):
            # 先在同一事务中核验恢复身份和执行实例，再写原账号 Token。
            # 拒绝必须向驱动抛出，不能先写兼容账号后再吞掉校验异常。
            recovered_core = registration.persist_core_account(
                int(attempt_id), access_token=access_token,
                account={"id": attempt.get("account_id"), "email": email,
                         **({"chatgpt_session": chatgpt_session} if chatgpt_session is not None else {}),
                         **({"totp_secret": totp_secret} if totp_secret else {}),
                         **({"email_source": email_source} if email_source else {}),
                         **({"proxy_used": proxy_used} if proxy_used else {}),
                         **({"extra_json": json.dumps(extra, ensure_ascii=False)} if extra else {})},
                run_id=getattr(_THREAD_CTX, "run_id", None),
                job_id=getattr(_THREAD_CTX, "job_id", None),
                execution_id=getattr(_THREAD_CTX, "execution_id", None),
            )

    # 核心恢复确认后沿用原入口补齐账号元数据并收口邮箱素材。
    account_id = persist_account_core(
        email=email,
        access_token=access_token,
        totp_secret=totp_secret,
        extra=extra,
        chatgpt_session=chatgpt_session,
        email_source=email_source,
        proxy_used=proxy_used,
    )
    if attempt_id is not None:
        try:
            from core.storage import registration

            payload = dict(extra or {})
            payload.update({"id": account_id, "email": email})
            if chatgpt_session is not None:
                payload["chatgpt_session"] = chatgpt_session
            result = recovered_core
            if result is None:
                result = registration.persist_core_account(
                    int(attempt_id),
                    access_token=access_token,
                    account=payload,
                    run_id=getattr(_THREAD_CTX, "run_id", None),
                    job_id=getattr(_THREAD_CTX, "job_id", None),
                    execution_id=getattr(_THREAD_CTX, "execution_id", None),
                )
            account_id = int(result.get("account_id") or account_id)
            # The account is now durable; any remaining work is explicitly
            # post-processing and can be recovered without re-registering.
            try:
                registration.advance_checkpoint(
                    int(attempt_id),
                    "postprocessing",
                    run_id=getattr(_THREAD_CTX, "run_id", None),
                    job_id=getattr(_THREAD_CTX, "job_id", None),
                    execution_id=getattr(_THREAD_CTX, "execution_id", None),
                    message="核心账号已持久化，进入独立后处理",
                )
            except Exception:
                logger.exception("[Job %s] 标记后处理 checkpoint 失败", getattr(_THREAD_CTX, "job_id", None))
        except Exception:
            logger.exception("[Job %s] 核心账号已写入兼容表，但 Attempt 核心持久化失败", getattr(_THREAD_CTX, "job_id", None))
    report_registered_account(account_id)
    return account_id


def recover_registration_attempts(*, limit: int = 100) -> list[dict]:
    """Recover interrupted Runs and return storage-neutral decisions.

    This is intentionally an adapter boundary: it does not mutate leases or
    create jobs.  Callers can schedule the returned action on the same Attempt.
    """
    from core.storage import registration

    # 启动时上一进程的 worker 已全部死亡：把残留 running Run 一律收口，
    # 再走原有的 interrupted 恢复；运行期不再按心跳清扫，避免误杀等码任务。
    registration.recover_stale_runs(stale_seconds=0)
    registration.recover_interrupted_runs()
    decisions = []
    for attempt in registration.list_attempts(limit=limit):
        snapshot = {
            "checkpoint": attempt.get("checkpoint"),
            "remote_identity_state": attempt.get("remote_identity_state"),
            "remote_account_state": attempt.get("remote_account_state"),
            "local_account_state": attempt.get("local_account_state"),
            "target_status": attempt.get("target_status"),
            "email_resume_capability": (attempt.get("data") or {}).get("email_resume_capability", "manual_only"),
            "has_password": bool((attempt.get("data") or {}).get("has_password")),
            "has_access_token": bool((attempt.get("data") or {}).get("has_access_token")),
            "account_id": attempt.get("account_id"),
            "active_execution": bool(attempt.get("active_execution_id")),
        }
        decisions.append({"attempt": attempt, "decision": decide_recovery(snapshot).as_dict()})
    return decisions


_PROGRESS_CONTEXT_ATTRS = (
    "job_id", "attempt_id", "run_id", "operation_run_id", "execution_id",
    "route_attempt_no", "progress_context", "step_instances",
)


def snapshot_progress_thread_context() -> dict:
    """Capture the worker's progress context so a child reader thread can report."""
    snapshot = {}
    for key in _PROGRESS_CONTEXT_ATTRS:
        value = getattr(_THREAD_CTX, key, None)
        snapshot[key] = dict(value) if isinstance(value, dict) else value
    return snapshot


def adopt_progress_thread_context(snapshot: dict | None) -> None:
    """Apply a captured worker context to the current (reader) thread."""
    if not isinstance(snapshot, dict):
        return
    for key in _PROGRESS_CONTEXT_ATTRS:
        if key not in snapshot:
            continue
        value = snapshot[key]
        setattr(_THREAD_CTX, key, dict(value) if isinstance(value, dict) else value)


def report_job_progress(stage: str, state: str = "running", detail: str | None = None) -> None:
    """注册驱动调用的轻量进度上报；CLI 场景没有 job_id 时自动忽略。"""
    job_id = getattr(_THREAD_CTX, "job_id", None)
    if not job_id:
        _advance_registration_checkpoint(stage, state, detail)
        return
    try:
        from core.registration import debug as registration_debug

        registration_debug.update_current_stage(stage, state=state, detail=detail)
    except Exception:
        logger.exception("[Job %s] 写入调试阶段标记失败: stage=%s state=%s", job_id, stage, state)
    try:
        _persist_job_progress(int(job_id), stage, state=state, detail=detail)
    except Exception:
        logger.exception("[Job %s] 写入进度失败: stage=%s state=%s", job_id, stage, state)
    _advance_registration_checkpoint(stage, state, detail)


def report_job_otp_evidence(
    *,
    request_kind: str | None = None,
    ui_ack: str | None = None,
    detail: str | None = None,
    failure_code: str | None = None,
) -> None:
    """Persist only redacted OTP delivery evidence for the active job."""
    job_id = getattr(_THREAD_CTX, "job_id", None)
    if not job_id:
        return
    try:
        db.record_job_otp_evidence(
            int(job_id),
            request_kind=request_kind,
            ui_ack=ui_ack,
            detail=detail,
            failure_code=failure_code,
        )
    except Exception:
        logger.exception("[Job %s] 写入 OTP 证据失败", job_id)


def report_registered_account(account_id: int) -> None:
    """注册主体一旦落库，立即把账号绑定到当前任务。

    2FA、Codex 或 WebUI 进程随后中断时，启动恢复逻辑仍能定位并保留这个账号。
    CLI 场景没有 job_id 时自动忽略。
    """
    job_id = getattr(_THREAD_CTX, "job_id", None)
    if not job_id:
        return
    try:
        db.update_job(int(job_id), account_id=int(account_id))
    except Exception:
        logger.exception("[Job %s] 绑定注册账号失败: account_id=%s", job_id, account_id)


def _append_job_log(job_id: int, message: str) -> None:
    try:
        job = db.get_job(job_id)
        log_file = job.get("log_file") if job else None
        if not log_file:
            return
        task_run_log.append(
            log_file,
            level="WARNING",
            message=message,
            task_id=int(job_id),
            stage="cancelling",
            event_type="run.cancel_requested",
        )
    except Exception:
        pass


def _random_display_name() -> str:
    """生成符合 OpenAI 限制的英文字母显示名。"""
    from core.registration.name_samples import random_display_name

    return random_display_name()


def _release_rejected_batch_email(email: str, *, batch_id: str, job_id: int) -> None:
    """释放本次领取但已被批次去重拒绝的邮箱租约。"""
    try:
        from core.email.provider import release_email

        release_email(
            email,
            status="available",
            note=f"注册批次 {batch_id} 已使用该邮箱，任务 #{job_id} 改领新邮箱",
        )
    except Exception:
        logger.exception(
            "[Service] 释放批次重复邮箱失败: batch_id=%s job_id=%s email=%s",
            batch_id,
            job_id,
            email,
        )


def _prepare_registration_args(
    email_source: str | None = None,
    *,
    batch_id: str | None = None,
    job_id: int | None = None,
    owner_kind: str | None = None,
    owner_id: str | int | None = None,
    acquisition_id: str | None = None,
) -> tuple[str, str, str]:
    """复用 CLI 的默认规则，为旧 Web 任务入口补齐注册参数。"""
    # 用模块属性读，支持 WebUI 热加载
    from config import register as _r, email as _e
    from core.email.provider import acquire_email
    from core.registration.profile_utils import generate_random_birthday

    email = str(getattr(_r, "REGISTER_EMAIL", "") or "").strip()
    name = str(getattr(_r, "REGISTER_NAME", "") or "").strip()
    # WebUI/配置里有时会把空值存成 "-"，这不是合法 OpenAI 显示名，按空处理并自动生成
    if name in {"-", "—", "无", "空", "none", "None", "null", "NULL"}:
        name = ""

    if not name:
        # 手动模式也自动生成显示名，减少配置负担
        name = _random_display_name()

    birthday = generate_random_birthday()

    # 邮箱领取会把池状态置为 used，因此放在所有其他准备逻辑之后。
    # 同一注册批次的 claim 历史即使任务失败也保留，避免释放回池的邮箱被批次内
    # 后续任务再次领取。重复候选暂时保持租约，先领取到新地址后再释放，避免本地
    # 邮箱池按 id 排序时反复拿到同一候选。
    normalized_batch_id = str(batch_id or "").strip()
    rejected: list[str] = []
    rejected_keys: set[str] = set()
    try:
        if email:
            if normalized_batch_id and not db.claim_registration_batch_email(
                normalized_batch_id,
                email,
                job_id=job_id,
                email_source=email_source,
            ):
                raise RuntimeError(
                    f"注册批次 {normalized_batch_id} 已使用邮箱，不能重复提交：{email}"
                )
        elif _e.USE_EMAIL_SERVICE:
            attempt = 0
            while not email:
                attempt += 1
                acquire_kwargs = {
                    "batch_id": normalized_batch_id or None,
                    "job_id": job_id,
                }
                # Remail 付费领取必须有 root owner 与稳定 acquisition_id；
                # 旧的无身份入口只继续支持非付费邮箱来源，不能静默生成临时 ID。
                from core.email.provider import requires_acquisition_identity

                if (requires_acquisition_identity(str(email_source or "").strip().lower())
                        or owner_kind is not None or owner_id is not None or acquisition_id is not None):
                    if not owner_kind or owner_id is None or not str(acquisition_id or "").strip():
                        raise RuntimeError("付费邮箱注册领取缺少稳定 owner/acquisition_id，已停止下单")
                    acquire_kwargs.update({
                        "owner_kind": owner_kind,
                        "owner_id": owner_id,
                        "acquisition_id": str(acquisition_id).strip(),
                    })
                candidate = str(acquire_email(email_source, **acquire_kwargs) or "").strip()
                if not candidate:
                    raise RuntimeError("邮箱来源返回空地址，无法继续注册")
                try:
                    accepted = not normalized_batch_id or db.claim_registration_batch_email(
                        normalized_batch_id,
                        candidate,
                        job_id=job_id,
                        email_source=email_source,
                    )
                except Exception:
                    _release_rejected_batch_email(
                        candidate,
                        batch_id=normalized_batch_id or f"job-{job_id or 0}",
                        job_id=int(job_id or 0),
                    )
                    raise
                if accepted:
                    email = candidate
                    break
                candidate_key = str(candidate or "").strip().lower()
                if candidate_key in rejected_keys:
                    raise RuntimeError(
                        f"注册批次 {normalized_batch_id} 的邮箱来源重复返回同一候选，"
                        f"无法领取新邮箱：{candidate}"
                    )
                rejected_keys.add(candidate_key)
                rejected.append(candidate)
                logger.warning(
                    "[Job %s] 批次邮箱重复，改领新邮箱: batch_id=%s email=%s attempt=%s",
                    job_id or "-",
                    normalized_batch_id,
                    candidate,
                    attempt,
                )
                # 拒绝的候选会保持 used，直到拿到新地址后才释放，因此邮箱池不会
                # 反复返回同一个地址；循环会一直尝试到池确实没有可用邮箱为止。
        else:
            raise RuntimeError(
                "手动模式未配置邮箱。请在 WebUI 配置页设置 REGISTER_EMAIL，"
                "或开启 USE_EMAIL_SERVICE 并从邮箱池领取。"
            )
    finally:
        for duplicate in rejected:
            _release_rejected_batch_email(
                duplicate,
                batch_id=normalized_batch_id or f"job-{job_id or 0}",
                job_id=int(job_id or 0),
            )

    return email, name, birthday


def _release_unconsumed_job_email(email: str | None, reason: str) -> None:
    """仅供明确未开始注册的管理路径回收尚未消耗的邮箱。"""
    if not email:
        return
    try:
        from core.email.provider import release_email_if_unconsumed

        release_email_if_unconsumed(email, note=f"任务未消耗，已自动回收: {reason[:180]}")
    except Exception:
        logger.exception("[Service] 回收未消耗邮箱失败: %s", email)


def _retain_job_email(email: str | None, reason: str, *, source: str | None = None) -> None:
    """中途失败时保留原邮箱，避免其他任务领取或自动停用。"""
    address = str(email or "").strip()
    if not address:
        return
    try:
        from core.email.provider import retain_email

        selected_source = retain_email(
            address,
            source=source,
            note=f"注册任务中途结束，保留给原任务链重跑: {str(reason or '')[:180]}",
        )
        logger.warning(
            "[Service] 已保留注册邮箱，等待原任务链重跑或人工对账: source=%s email=%s",
            selected_source,
            address,
        )
    except Exception:
        logger.exception("[Service] 保留注册邮箱失败: %s", address)


def _mark_job_email_permanently_unusable(
    email: str | None,
    reason: str,
    *,
    source: str | None,
) -> bool:
    """仅处理 OAuth 的结构化永久失效结果，且必须使用任务已确认的来源。"""
    address = str(email or "").strip()
    if not address:
        return False
    selected_source = str(source or "").strip()
    if not selected_source:
        logger.error("[Service] 缺少任务邮箱来源，拒绝标记邮箱永久失效: %s", address)
        return False
    try:
        from core.email.provider import mark_email_permanently_unusable

        resolved_source = mark_email_permanently_unusable(
            address,
            source=selected_source,
            note=f"上游明确确认账号永久失效: {str(reason or '')[:180]}",
        )
        logger.warning(
            "[Service] 已按上游明确结果标记注册邮箱永久失效: source=%s email=%s",
            resolved_source,
            address,
        )
        return True
    except Exception:
        logger.exception("[Service] 标记注册邮箱永久失效失败: %s", address)
        return False


def _mark_registration_attempt_deactivated(
    account_id: int | None,
    reason: str,
    *,
    error_code: str | None = None,
) -> bool:
    """收口上游已明确永久失效的 Attempt 与已落库账号。"""
    normalized_reason = str(reason or "账号已明确永久失效").strip()[:1000]
    normalized_code = str(error_code or "").strip()[:120]
    try:
        resolved_account_id = int(account_id) if account_id is not None else None
    except (TypeError, ValueError):
        resolved_account_id = None
    changed = False
    attempt_id = getattr(_THREAD_CTX, "attempt_id", None)
    if attempt_id is not None:
        try:
            from core.storage import registration

            registration.advance_checkpoint(
                int(attempt_id),
                "failed",
                run_id=getattr(_THREAD_CTX, "run_id", None),
                job_id=getattr(_THREAD_CTX, "job_id", None),
                execution_id=getattr(_THREAD_CTX, "execution_id", None),
                event_type="account_deactivated",
                level="WARNING",
                message=normalized_reason,
                detail={"account_unusable_error_code": normalized_code} if normalized_code else {},
                remote_identity_state="confirmed",
                remote_account_state="confirmed",
                local_account_state="persisted" if resolved_account_id is not None else "none",
                target_status="deactivated",
            )
            changed = True
        except Exception:
            logger.exception("[Job %s] 写入账号永久失效 Attempt 失败", getattr(_THREAD_CTX, "job_id", None))

    if resolved_account_id is not None:
        try:
            changed = db.mark_account_deactivated(
                resolved_account_id,
                normalized_reason,
                source="registration_postprocess",
            ) or changed
        except Exception:
            logger.exception("[Service] 标记已落库账号永久失效失败: account_id=%s", resolved_account_id)
    return changed


def _mark_completed_registration_email(
    email: str | None,
    account_id: int | None,
    *,
    resumed: bool = False,
    source: str | None = None,
) -> bool:
    """注册主体成功后把邮箱收口为已使用，并让邮箱服务登记 OpenAI。"""
    if not email:
        return False
    try:
        from core.email.provider import release_email

        note_prefix = "继续注册已完成" if resumed else "注册已完成"
        release_kwargs = {"source": source} if source else {}
        resolved_source = release_email(
            email,
            status="used",
            note=f"{note_prefix}，已绑定账号 #{account_id or '-'}",
            **release_kwargs,
        )
        logger.info(
            "[Service] 已收口注册账号邮箱: source=%s account_id=%s resumed=%s",
            resolved_source,
            account_id,
            resumed,
        )
        return True
    except Exception:
        logger.exception("[Service] 收口注册账号邮箱失败: account_id=%s resumed=%s", account_id, resumed)
        return False


def _mark_completed_resume_email(
    email: str | None,
    account_id: int | None,
    *,
    source: str | None = None,
) -> bool:
    """恢复任务成功后把曾被失败分支标记的邮箱重新收口为已使用。"""
    return _mark_completed_registration_email(email, account_id, resumed=True, source=source)


def _registration_proxy_retry_limit() -> int:
    """读取注册换线重试次数；只允许有限次数，避免任务无限占用线程。"""
    try:
        from config import proxy as proxy_config

        value = int(getattr(proxy_config, "REGISTRATION_PROXY_RETRIES", 2) or 0)
    except (TypeError, ValueError, ImportError):
        value = 2
    return max(0, min(3, value))


def _registration_proxy_retry_delay() -> float:
    try:
        from config import proxy as proxy_config

        value = float(getattr(proxy_config, "REGISTRATION_PROXY_RETRY_DELAY", 1.0) or 0)
    except (TypeError, ValueError, ImportError):
        value = 1.0
    return max(0.0, min(10.0, value))


def _is_transient_registration_proxy_error(error: object) -> bool:
    """只识别线路级瞬时错误，不把页面状态错误伪装成可重试。"""
    text = str(error or "").lower()
    if not text:
        return False
    markers = (
        "err_tunnel_connection_failed",
        "err_proxy_connection_failed",
        "err_connection_reset",
        "err_connection_closed",
        "err_timed_out",
        "proxy connection",
        "ssl_error_syscall",
        "err_ssl_protocol_error",
        "err_ssl_version_or_cipher_mismatch",
        "ssl handshake",
        "ssl protocol",
        "tls handshake",
        "tls error",
        "unexpected eof while reading",
        "remote end closed connection",
        "connection aborted",
        "chrome-error://chromewebdata/",
    )
    if any(marker in text for marker in markers):
        return True
    # A blank ChatGPT auth shell is recorded as an element-not-found error,
    # but it is a recoverable line-level failure when no account checkpoint
    # exists. The empty state snapshot is safe to retry with a new IP.
    empty_actions = "'actions': []" in text or '"actions": []' in text
    empty_inputs = "'inputs': []" in text or '"inputs": []' in text
    return (
        "找不到邮箱输入框/邮箱入口" in text
        and "chatgpt.com/auth/login" in text
        and empty_actions
        and empty_inputs
    )


def _is_pre_account_transport_failure(result: dict | None) -> bool:
    """识别认证页挂载前的线路失败，不把它升级成待人工对账。"""
    if not isinstance(result, dict):
        return False
    if (result.get("route_recovery_blocked") is True
            or result.get("cause_code") == "registration_route_close_failed"):
        return False
    if _has_registration_safety_fence(result):
        return False
    error_text = str(result.get("error") or "").strip().lower()
    if any(marker in error_text for marker in ("passwordtransitiontimeout", "密码提交", "password submit")):
        return False
    return _is_transient_registration_proxy_error(result.get("error"))


def _has_registration_safety_fence(result: dict) -> bool:
    """判断结果是否已有账号、检查点或明确不可用状态，禁止从头换线。"""
    dead_codes = {"account_deactivated", "account_deleted", "account_banned"}
    if (
        result.get("account_id") is not None
        or result.get("request_unknown")
        or result.get("pending_submission_id")
        or result.get("registration_pending")
        or str(result.get("access_token") or "").strip()
        or result.get("manual_reconcile")
        or result.get("email_permanently_unusable") is True
        or str(result.get("error_code") or "").strip().lower() in dead_codes
        or str(result.get("account_unusable_error_code") or "").strip().lower() in dead_codes
    ):
        return True
    for key in ("remote_identity", "remote_identity_state"):
        identity = str(result.get(key) or "").strip().lower()
        if identity not in {"", "unknown", "not_started"}:
            return True
    if str(result.get("remote_account_state") or "").strip().lower() not in {
        "", "unknown", "not_started"
    }:
        return True
    checkpoint = str(
        result.get("checkpoint") or result.get("registration_checkpoint") or ""
    ).strip().lower()
    if checkpoint not in {"", "created", "email_claimed", "auth_started"}:
        return True
    error_text = str(result.get("error") or "").strip().lower()
    return any(marker in error_text for marker in ("passwordtransitiontimeout", "密码提交", "password submit"))


def _confirmed_registration_proxy_transport_failure(result: object) -> bool:
    """连接故障和实际使用当前租约必须都有驱动明确事实，旧窗口不能污染新租约。"""
    return (
        isinstance(result, dict)
        and result.get("proxy_transport_failure") is True
        and result.get("current_lease_route_verified") is True
    )


def _job_uses_local_roxy_snapshot(job: dict) -> bool:
    """CF换线只信任务冻结的本地Roxy快照，不使用当前全局驱动回退。"""
    snapshot = job.get("config_snapshot")
    if not isinstance(snapshot, dict):
        data = job.get("data")
        snapshot = data.get("config_snapshot") if isinstance(data, dict) else None
    return (isinstance(snapshot, dict) and bool(snapshot.get("registration_driver"))
            and normalize_registration_driver(snapshot["registration_driver"]) == "roxy")


def _confirmed_registration_cf_proxy_failure(
    result: object,
    job: dict,
    *,
    email: str,
    fact_context: dict,
) -> bool:
    """本轮邮箱入口的CF强回执可隔离线路，不代表浏览器已允许重开。"""
    if (not isinstance(result, dict)
            or str(job.get("job_type") or "") not in {"registration", "registration_resume"}
            or not _job_uses_local_roxy_snapshot(job)
            or result.get("current_lease_route_verified") is not True
            or result.get("cause_code") != "auth_cloudflare_challenge"
            or result.get("success")
            or result.get("access_token")
            or result.get("core_persisted")):
        return False
    original_email = str(email or "").strip().casefold()
    if not original_email or original_email != str(result.get("email") or "").strip().casefold():
        return False
    job_email = str(job.get("email") or "").strip().casefold()
    if job_email and job_email != original_email:
        return False
    for key in ("checkpoint", "registration_checkpoint"):
        if str(result.get(key) or "").strip().lower() in {"core_persisted", "completed"}:
            return False
    diagnostics = result.get("cause_diagnostics")
    if (not isinstance(diagnostics, dict)
            or type(diagnostics.get("http_status")) is not int
            or diagnostics["http_status"] != 403
            or diagnostics.get("auth_endpoint") not in {"nextauth_signin", "nextauth_csrf"}
            or diagnostics.get("response_kind") != "cloudflare_challenge"):
        return False
    context = result.get("cf_proxy_rotation_context")
    if not isinstance(context, dict) or fact_context.get("job_id") != job.get("id"):
        return False
    for key in ("job_id", "attempt_id", "run_id", "execution_id"):
        current = fact_context.get(key)
        if (current is None or current == "" or type(context.get(key)) is not type(current)
                or context.get(key) != current):
            return False
    return True


def _confirmed_registration_cf_proxy_rotation(
    result: object,
    job: dict,
    *,
    email: str,
    fact_context: dict,
) -> bool:
    """只有当前CF事实且原环境已确认关闭，才允许在新租约上继续。"""
    return (
        _confirmed_registration_cf_proxy_failure(result, job, email=email, fact_context=fact_context)
        and result.get("cf_proxy_rotation_ready") is True
        and isinstance(result.get("cf_proxy_rotation_profile_id"), str)
    )


def _cf_proxy_new_ip_unverified_result(
    result: dict, *, previous_ip_present: bool, new_ip_present: bool, repeated_ip: bool,
    previous_cause: dict | None = None,
) -> dict:
    """只停止本轮不可核验的换线，保留CF原因、原身份和历史未知提交。"""
    return {
        **result,
        "cf_proxy_previous_cause": dict(previous_cause) if previous_cause is not None else {
            "cause_code": result.get("cause_code"),
            "cause_diagnostics": dict(result.get("cause_diagnostics") or {}),
        },
        "cause_code": "cf_proxy_new_ip_unverified",
        "cause_diagnostics": {"previous_exit_ip_present": previous_ip_present,
                              "exit_ip_present": new_ip_present, "exit_ip_repeated": repeated_ip},
        "error_code": "cf_proxy_new_ip_unverified",
        "error": "cf_proxy_new_ip_unverified: CF换线未获得可核验的新出口IP，停止本轮内部换线，保留原任务重跑",
    }


def _should_retry_registration_resume_with_new_proxy(
    result: object,
    job: dict,
    retry_attempt: int,
    *,
    existing_password: str,
) -> bool:
    """原身份仅在本轮初始登录 GET 明确失败时有界换线，不重放未知认证 POST。"""
    if (str(job.get("job_type") or "") != "registration_resume"
            or retry_attempt >= _registration_proxy_retry_limit()
            or not str(existing_password or "").strip()
            or not _confirmed_registration_proxy_transport_failure(result)):
        return False
    original_email = str(job.get("email") or "").strip().casefold()
    return (
        bool(original_email)
        and original_email == str(result.get("email") or "").strip().casefold()
        and result.get("resume_login_get_transport_failure") is True
        and result.get("resume_proxy_rotation_ready") is True
        and isinstance(result.get("resume_proxy_rotation_profile_id"), str)
        and bool(result["resume_proxy_rotation_profile_id"].strip())
        and not result.get("success")
        and not result.get("access_token")
    )


def _should_retry_registration_with_new_proxy(
    result: object,
    proxy_lease: object,
    retry_attempt: int,
) -> bool:
    """决定是否释放当前线路并用新线路重新执行整段浏览器注册。"""
    if retry_attempt >= _registration_proxy_retry_limit():
        return False
    if not isinstance(result, dict):
        return False
    if (result.get("route_recovery_blocked") is True
            or result.get("cause_code") == "registration_route_close_failed"):
        return False
    if "route_recovery_ready" in result:
        # 已参与保留现场的驱动必须由专门交接分支恢复，不能回退整段重注册。
        return False
    # 已落库的账号、待邮箱验证检查点或 access token 都不能再从头注册。
    # 明确的资料页拒绝也只做分类和人工对账，不自动新建第二个账号。
    if result.get("account_id") is not None or result.get("registration_pending"):
        return False
    if str(result.get("access_token") or "").strip():
        return False
    # 本地尚未拿到 account_id 并不等于远端尚未创建账号；只要身份或
    # checkpoint 已推进，就必须先走恢复/对账，禁止从头注册同一邮箱。
    if _has_registration_safety_fence(result):
        return False
    from core.registration.route_recovery import result_route_failure

    failure = result_route_failure(result)
    if failure is not None:
        # 外层只能重建未发生身份写入的认证；其余动作由驱动保留现场续接。
        return failure.operation == "preauth" and failure.replay_safe
    # Auth authorize 在密码、OTP 和账号持久化之前被当前边缘路由拒绝时，
    # Protocol 会明确标记 retry_as_new_route。此时可释放 1024Proxy 租约后
    # 继续使用同一原邮箱重跑；任何未带该结构化标记的 HTTP 4xx 仍不自动重试。
    if (
        bool(result.get("retry_as_new_route"))
        and str(result.get("error_code") or "") == "auth_route_rejected"
    ):
        return (
            not _has_registration_safety_fence(result)
            and str(result.get("remote_identity") or "").strip().lower() in {"", "unknown"}
            and not result.get("request_unknown")
            and not result.get("manual_reconcile")
        )
    try:
        from core.auth.challenge import safe_to_start_new_registration

        pre_auth_transport_failure = _is_pre_account_transport_failure(result)
        if not safe_to_start_new_registration(result):
            # Before the email/auth page mounts, the remote identity is often
            # still unknown. A pure transport failure at that point has not
            # acknowledged account creation, so it is safe to rotate the
            # disposable registration route. A legacy driver may still carry
            # request_unknown for this pre-account transport failure; the
            # durable account/checkpoint guards above remain authoritative.
            if not pre_auth_transport_failure:
                return False
    except Exception:
        # Keep the existing conservative guards if the compatibility adapter
        # cannot be imported during a legacy test/bootstrap path.
        pass
    return _is_transient_registration_proxy_error(result.get("error"))


def _is_retryable_registration_proxy_acquisition_error(error: object) -> bool:
    """识别代理申请阶段的可恢复错误，避免配置类错误被盲目重试。"""
    text = str(error or "").lower()
    if not text:
        return False
    if _is_transient_registration_proxy_error(error):
        return True
    # 1024Proxy 的底层异常会被 acquire_* 统一包成这两类错误；其中也包含
    # 批次返回重复/隔离端点的情况，下一次请求会使用新的轮换序号。
    return "1024proxy 获取失败" in text or "1024proxy 批量获取失败" in text


def _registration_proxy_correlation(job_id: int, job: dict | None) -> dict[str, int | None]:
    """Resolve durable operation IDs without making them a runtime dependency."""
    current = job if isinstance(job, dict) else {}
    raw_data = current.get("data")
    data = raw_data if isinstance(raw_data, dict) else {}
    account_id = current.get("account_id")
    if account_id is None:
        account_id = data.get("account_id")
    operation_task_id = current.get("operation_task_id")
    if operation_task_id is None:
        operation_task_id = data.get("operation_task_id")
    operation_run_id = current.get("operation_run_id")
    if operation_run_id is None:
        operation_run_id = data.get("operation_run_id")
    if operation_run_id is None:
        operation_run_id = getattr(_THREAD_CTX, "operation_run_id", None)

    # Projection writes may lag the legacy job row. When the mapping is already
    # present, fill the correlation from its durable task/current run; a
    # compatibility-only schema simply keeps these fields nullable.
    if operation_task_id is None:
        try:
            from core import operation_task_store

            root_job_id = int(current.get("root_job_id") or job_id)
            raw_task_type = str(current.get("job_type") or "registration").strip().lower()
            task_type = raw_task_type if raw_task_type in {
                "registration", "registration_resume", "codex_retry", "twofa_retry",
            } else "registration"
            operation_task = operation_task_store.find_task_by_source(
                "registration_chains", f"{root_job_id}:{task_type}"
            )
            if operation_task:
                operation_task_id = operation_task.get("id")
                if operation_run_id is None:
                    operation_run_id = operation_task.get("last_run_id")
                if account_id is None:
                    account_id = operation_task.get("account_id")
        except Exception:
            logger.debug("[Job %s] operation proxy correlation unavailable", job_id, exc_info=True)

    def optional_int(value: object) -> int | None:
        if value is None or str(value).strip() == "":
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    return {
        "account_id": optional_int(account_id),
        "operation_task_id": optional_int(operation_task_id),
        "operation_run_id": optional_int(operation_run_id),
    }


def _acquire_registration_proxy_with_retries(
    *,
    acquire_proxy,
    job_id: int,
    batch_id: str | None,
    batch_size: int,
    batch_workers: int,
    progress_callback,
    log_logger: logging.Logger,
    account_id: int | None = None,
    purpose: str | None = "registration",
    operation_task_id: int | None = None,
    operation_run_id: int | None = None,
    registration_job_id: int | None = None,
    route_attempt_no: int | None = None,
    country: str | None = None,
    retry_kind: str = "proxy_acquisition",
    excluded_exit_ip: str | None = None,
    timeout: float | None = None,
):
    """兼容调用入口；供应商重试由独立池维护，任务只等待一次领取。"""
    check_stop_requested()
    correlation = {
        "account_id": account_id, "purpose": purpose,
        "operation_task_id": operation_task_id, "operation_run_id": operation_run_id,
        "registration_job_id": registration_job_id if registration_job_id is not None else job_id,
        "route_attempt_no": route_attempt_no,
    }
    acquire_kwargs = {
        "job_id": job_id,
        "progress_callback": progress_callback,
        "cancel": check_stop_requested,
        **{key: value for key, value in correlation.items() if value is not None},
    }
    if country:
        acquire_kwargs["country"] = country
    if excluded_exit_ip:
        acquire_kwargs["excluded_exit_ip"] = excluded_exit_ip
    if timeout is not None:
        seconds = float(timeout)
        # 批次的 0 表示无限等待，不能直接传成代理池的立即到期预算。
        acquire_kwargs["timeout"] = float("inf") if seconds == 0 else seconds
    return acquire_proxy(**acquire_kwargs)


def validate_registration_workers(value: Any) -> int:
    """批次并发按正整数原值保存，由配置中的全局、驱动和批次额度共同裁决。"""
    if isinstance(value, str):
        value = value.strip()
        if not value.isascii() or not value.isdigit():
            raise ValueError("workers 必须为正整数")
        value = int(value)
    if type(value) is not int or value < _MIN_MAX_WORKERS:
        raise ValueError("workers 必须为正整数")
    return value


def _normalize_workers(max_workers: int | None) -> int:
    if max_workers is None:
        return _DEFAULT_MAX_WORKERS
    return validate_registration_workers(max_workers)


def _registration_worker_capacity() -> int:
    from core.operations.executor import configured_workers

    return configured_workers()


def get_executor(max_workers: int | None = None) -> AccountOperationExecutor:
    """返回按需承载已获准任务的执行器；批次 workers 不再重建业务预算。"""
    from core.runtime.execution_access import require_execution_component
    require_execution_component()
    global _executor, _executor_workers
    with _executor_lock:
        if max_workers is not None:
            _executor_workers = _normalize_workers(max_workers)
        if _executor is None:
            _executor = AccountOperationExecutor(
                _registration_worker_capacity, thread_name_prefix="reg-worker",
            )
    return _executor


def configure_submission_workers(max_workers: int | None = None) -> int:
    """Freeze requested batch concurrency without creating an execution carrier."""
    global _executor_workers
    with _executor_lock:
        if max_workers is not None:
            _executor_workers = _normalize_workers(max_workers)
        return _executor_workers


def get_executor_workers() -> int:
    """新批次请求的默认并发数；实际执行仍受共享许可限制。"""
    with _executor_lock:
        return _executor_workers


def registration_executor_status() -> dict:
    """Local counters only; status cannot create the lazy executor or read DB."""
    with _executor_lock:
        executor = _executor
    if executor is None:
        return {"accepted": 0, "active": 0, "generation": 0,
                "retired_pools": 0, "current_pool_workers": None}
    return executor.runtime_status()


def dispatcher_status() -> dict:
    with _DISPATCH_LOCK:
        return {"started": _DISPATCH_THREAD is not None,
                "alive": bool(_DISPATCH_THREAD and _DISPATCH_THREAD.is_alive()),
                "stopping": _DISPATCH_STOP.is_set(), "in_flight": len(_DISPATCHING_JOBS)}


def shutdown_executor(wait: bool = True) -> None:
    global _executor
    stop_dispatcher()
    with _executor_lock:
        executor, _executor = _executor, None
    if executor is not None:
        executor.shutdown(wait=wait)


def close_runtime_executor(timeout: float = 3.0) -> bool:
    """Retain a managed executor until its real thread teardown succeeds."""
    global _executor
    with _executor_lock:
        executor = _executor
    if executor is None:
        return True
    if not executor.close_runtime(timeout=timeout):
        return False
    with _executor_lock:
        if _executor is not executor:
            return False
        _executor = None
    return True


def _claim_job_for_worker(job_id: int) -> bool:
    from core.registration.admission import verify_job_execution

    return verify_job_execution(job_id)


def _execute_queued_job(job: dict) -> None:
    """本地 worker 已可用才申请许可，满额时保留原数据库队列。"""
    from core.registration import admission

    job_id = int(job["id"])

    def execute():
        current = db.get_job(job_id) or job
        job_type = str(current.get("job_type") or "registration")
        if job_type in {"codex_retry", "twofa_retry"}:
            worker = _run_codex_retry_job if job_type == "codex_retry" else _run_twofa_retry_job
            return worker(
                job_id, current["log_file"], str(current.get("email") or ""),
                int(current["account_id"]), current.get("registration_account_task_id"),
            )
        return _run_one_job(job_id, current["log_file"])

    admission.run_job(job_id, execute)


def close_jobs_for_completed_account_tasks(*, limit: int = 50) -> int:
    """账号配置子任务已成功、但注册任务仍停在 partial/failed 时收口。

    2FA/套餐重跑是入队式执行：事务内即时收口，同时由定期对账修复历史
    成功但未触发回调的子任务。
    """
    from core.storage import postgres
    from psycopg.rows import dict_row

    global _COMPLETED_ACCOUNT_TASKS_CURSOR
    if not postgres.enabled():
        return 0
    jobs_table = postgres.qualified("registration_jobs")
    tasks_table = postgres.qualified("operation_tasks")
    runs_table = postgres.qualified("operation_runs")
    registration_runs_table = postgres.qualified("registration_runs")
    try:
        with postgres.connect(row_factory=dict_row) as conn:
            with conn.cursor() as cur:
                candidate_sql = f"""
                    SELECT DISTINCT j.id AS job_id,
                                    child_task.id AS child_task_id,
                                    child_run.id AS child_run_id
                    FROM {jobs_table} j
                    JOIN {tasks_table} child_task
                      ON child_task.account_id = j.account_id
                    JOIN {runs_table} child_run
                      ON child_run.id = child_task.last_run_id
                     AND child_run.status = 'success'
                    WHERE j.status IN ('partial_success', 'failed')
                      AND (j.id, child_task.id) > (%s, %s)
                      AND (
                        child_task.data->>'source_job_id' = j.id::text
                        OR EXISTS (
                            SELECT 1
                            FROM {registration_runs_table} registration_run
                            WHERE registration_run.id = CASE
                                WHEN child_task.data->>'registration_run_id' ~ '^[0-9]+$'
                                THEN (child_task.data->>'registration_run_id')::bigint
                                ELSE NULL
                            END
                              AND registration_run.job_id = j.id
                        )
                      )
                    ORDER BY j.id, child_task.id
                    LIMIT %s
                    """
                candidate_limit = max(1, int(limit))
                cursor = _COMPLETED_ACCOUNT_TASKS_CURSOR
                cur.execute(candidate_sql, (*cursor, candidate_limit))
                rows = cur.fetchall()
                if not rows and cursor != (0, 0):
                    # 到尾部后只回绕一次，每轮仍最多处理 limit 个候选。
                    _COMPLETED_ACCOUNT_TASKS_CURSOR = (0, 0)
                    cur.execute(candidate_sql, (0, 0, candidate_limit))
                    rows = cur.fetchall()
                candidates = [
                    (int(row["job_id"]), int(row["child_task_id"]), int(row["child_run_id"]))
                    for row in rows
                ]
                _COMPLETED_ACCOUNT_TASKS_CURSOR = (
                    candidates[-1][:2] if candidates else (0, 0)
                )
    except Exception:
        logger.exception("[Service] 读取账号配置对账候选失败")
        return 0
    closed = 0
    for job_id, child_task_id, child_run_id in candidates:
        try:
            from core.storage.operations import registration_completion

            with postgres.connect(row_factory=dict_row) as conn:
                with conn.cursor() as cur:
                    changed = registration_completion.reconcile_parent_registration_job_for_child(
                        cur, child_task_id, child_run_id=child_run_id,
                    )
            if changed:
                _finish_registration_run(
                    "success", result_summary={"job_id": job_id, "status": "success",
                                               "manual_reconcile": "account_setup_completed"},
                )
                try:
                    from core import operation_task_store

                    operation_task_store.sync_registration_job(job_id)
                except Exception:
                    logger.exception("[Job %s] 同步账号配置收口投影失败", job_id)
                closed += 1
        except Exception:
            logger.exception("[Job %s] 账号配置收口失败", job_id)
    return closed


def dispatch_pending_once() -> int:
    """先只读筛选剩余业务容量，再提交候选；原子认领仍在 worker 内完成。"""
    from core.registration.admission import dispatch_candidates, pending_jobs

    from core.operations.executor import ScopedClaimWork
    from core.runtime.execution_access import scoped_claim_allowed
    if not scoped_claim_allowed():
        return 0
    if not _DISPATCH_PASS_LOCK.acquire(blocking=False):
        return 0
    try:
        pool = get_executor()
        slots = pool.available_slots()
        if slots <= 0:
            return 0
        jobs = pending_jobs()
        with _DISPATCH_LOCK:
            in_flight = list(_DISPATCHING_JOBS.values())
        candidates = dispatch_candidates(jobs, in_flight=in_flight, limit=slots)
        submitted = 0
        for job in candidates:
            job_id = int(job["id"])
            with _DISPATCH_LOCK:
                _DISPATCHING_JOBS[job_id] = job
            try:
                future = pool.try_submit(ScopedClaimWork(_execute_queued_job), job)
            except Exception:
                with _DISPATCH_LOCK:
                    _DISPATCHING_JOBS.pop(job_id, None)
                logger.exception("[Service] executor_submit_failed：注册任务 #%s 保留排队", job_id)
                continue
            if future is None:
                with _DISPATCH_LOCK:
                    _DISPATCHING_JOBS.pop(job_id, None)
                break
            submitted += 1

            def finished(completed, source_id=job_id):
                with _DISPATCH_LOCK:
                    _DISPATCHING_JOBS.pop(source_id, None)
                try:
                    completed.result()
                except Exception:
                    logger.exception("[Service] 注册调度异常：任务 #%s", source_id)

            future.add_done_callback(finished)
        return submitted
    finally:
        _DISPATCH_PASS_LOCK.release()


def notify_dispatch() -> None:
    _DISPATCH_WAKE.set()


def _enqueue_job(job_id: int, *, account_task_id: int | None = None) -> None:
    """持久保存依赖关系后开放派发，避免其他进程读到尚未完成的入队。"""
    if not db._patch_job(int(job_id), {
        "registration_dispatch_ready": True,
        "registration_account_task_id": account_task_id,
    }):
        raise RuntimeError("注册任务入队记录不存在")
    start_dispatcher()
    notify_dispatch()


def start_dispatcher(*, interval_seconds: float = 0.5) -> bool:
    """恢复阶段结束后启动扫描；不为历史 interrupted 任务创建新注册。"""
    from core.runtime.execution_access import component_start_allowed
    if not component_start_allowed():
        return False
    global _DISPATCH_THREAD, _DISPATCH_INTERVAL
    with _DISPATCH_LOCK:
        if _DISPATCH_THREAD is not None and _DISPATCH_THREAD.is_alive():
            notify_dispatch()
            return False
        _DISPATCH_INTERVAL = max(0.05, float(interval_seconds))
        _DISPATCH_STOP.clear()

        def loop():
            ticks = 0
            while not _DISPATCH_STOP.is_set():
                _DISPATCH_WAKE.clear()
                try:
                    dispatch_pending_once()
                except Exception:
                    logger.exception("[Service] scheduler_store_unavailable：暂停本轮注册准入")
                ticks += 1
                if ticks % 60 == 0:
                    try:
                        from core.storage import registration as registration_store

                        registration_store.close_jobs_for_interrupted_runs()
                        registration_store.close_stuck_running_jobs()
                        close_jobs_for_completed_account_tasks()
                    except Exception:
                        logger.exception("[Service] 收口中断任务行失败")
                    try:
                        from core.registration import auto_retry

                        auto_retry.run_once()
                    except Exception:
                        logger.exception("[Service] 自动重试扫描失败")
                _DISPATCH_WAKE.wait(_DISPATCH_INTERVAL)

        _DISPATCH_THREAD = threading.Thread(target=loop, name="registration-dispatcher", daemon=True)
        _DISPATCH_THREAD.start()
        return True


def stop_dispatcher(*, timeout: float = 2.0) -> bool:
    _DISPATCH_STOP.set()
    _DISPATCH_WAKE.set()
    with _DISPATCH_LOCK:
        thread = _DISPATCH_THREAD
    if thread is not None and thread is not threading.current_thread():
        thread.join(timeout=max(0, timeout))
    return thread is None or not thread.is_alive()


# ============================================================
# 单任务执行：日志重定向到任务专属文件
# ============================================================

class _JobLogContext:
    """让本线程的根 logger 多一个脱敏 Run JSONL handler，结束后移除。"""

    def __init__(self, log_path: str, *, task_id: int | None = None):
        self.log_path = log_path
        self.task_id = task_id
        self.handler: logging.Handler | None = None
        self._stage_scope = None

    def __enter__(self):
        task_run_log.resolve_path(self.log_path, for_write=True).parent.mkdir(parents=True, exist_ok=True)
        # 具体阶段由 report_job_progress/TaskReporter 推进；这里仅建立注册任务
        # 的初始边界，ContextVar 退出时恢复，避免线程池复用污染下一任务。
        self._stage_scope = task_run_log.stage_context(
            "registration",
            task_id=self.task_id,
            run_id=getattr(_THREAD_CTX, "run_id", None),
            identifier_namespace="registration",
        )
        self._stage_scope.__enter__()
        self.handler = task_run_log.TaskRunLogHandler(
            self.log_path,
            task_id=self.task_id,
            stage="registration",
        )
        self.handler.setLevel(logging.INFO)
        # 按线程 ID 过滤，重名线程也不能串写任务日志。
        thread_id = threading.get_ident()
        self.handler.addFilter(lambda r: r.thread == thread_id)
        logging.getLogger().addHandler(self.handler)
        return self

    def __exit__(self, exc_type, exc, tb):
        if self.handler is not None:
            self.handler.close()
            logging.getLogger().removeHandler(self.handler)
        if self._stage_scope is not None:
            self._stage_scope.__exit__(exc_type, exc, tb)
            self._stage_scope = None


def _run_one_job(job_id: int, log_file: str) -> None:
    """单任务入口（线程池里跑这个）。"""
    log_logger = logging.getLogger('core.registration_service')
    _activate_job(job_id)

    # 取消检查：用户可能在任务排队期间点了"取消排队"，把 status 改成了 cancelled。
    # 因为 Future 已经 submit 进线程池无法撤回，只能在真正执行前自检一下，跳过 cancelled 的。
    try:
        current = db.get_job(job_id)
    except Exception:
        _deactivate_job(job_id)
        raise
    if not current:
        log_logger.info(f"[Job {job_id}] 任务记录已删除，跳过执行")
        _deactivate_job(job_id)
        return
    batch_id = str(current.get("batch_id") or "").strip()
    try:
        batch_size = max(1, int(current.get("batch_size") or 1))
    except (TypeError, ValueError):
        batch_size = 1
    try:
        batch_workers = max(1, int(current.get("batch_workers") or 1))
    except (TypeError, ValueError):
        batch_workers = 1
    # 重试子任务要继续挂在原批次下，供 UI/统计合并展示；但它是一个新的
    # 独立执行，不应再次加入原批次的代理预取和隔离状态。
    is_retry_job = current.get("parent_job_id") is not None
    proxy_batch_id = batch_id if batch_id and batch_size > 1 and not is_retry_job else None
    proxy_batch_size = batch_size if proxy_batch_id else 1
    proxy_batch_workers = batch_workers if proxy_batch_id else 1
    if current.get("status") == "cancelled":
        log_logger.info(f"[Job {job_id}] 已被用户取消，跳过执行")
        if proxy_batch_id:
            try:
                from core.proxy.provider import finalize_registration_proxy_batch

                finalize_registration_proxy_batch(proxy_batch_id)
            except Exception:
                logger.exception("[Job %s] 收口已取消注册批次失败", job_id)
        _deactivate_job(job_id)
        return

    try:
        claimed = _claim_job_for_worker(job_id)
    except Exception:
        _deactivate_job(job_id)
        raise
    if not claimed:
        # 停止/取消可能发生在工作线程刚从线程池取出任务、尚未开始执行的窗口。
        # 条件抢占失败表示数据库状态已经被控制接口改变，不能再把它启动回来。
        latest = db.get_job(job_id) or {}
        if latest.get("status") == "stopping":
            db.transition_job_status(
                job_id,
                ("stopping",),
                "stopped",
                completed_at=_now_iso(),
                error="用户手动停止",
            )
        _deactivate_job(job_id)
        return
    _ensure_registration_run_context(db.get_job(job_id) or current)
    _bind_progress_route_context((db.get_job(job_id) or current).get("route_attempt_no") or 1)
    proxy_correlation = _registration_proxy_correlation(job_id, db.get_job(job_id) or current)
    _THREAD_CTX.operation_run_id = proxy_correlation.get("operation_run_id")
    _bind_progress_route_context((db.get_job(job_id) or current).get("route_attempt_no") or 1)
    try:
        initial_route_attempt_no = max(1, int(current.get("route_attempt_no") or 1))
    except (TypeError, ValueError):
        initial_route_attempt_no = 1
    proxy_correlation.update({
        "registration_job_id": job_id,
        "route_attempt_no": initial_route_attempt_no,
    })
    registration_country = _registration_proxy_country_for_job(
        db.get_job(job_id) or current
    )
    _bind_progress_route_context(initial_route_attempt_no)
    _persist_job_progress(job_id, "network", state="running", detail="正在申请或分配网络线路")
    # 代理申请回调可能由供应商适配层的其他线程触发；提前捕获步骤实例，
    # 回调不依赖目标线程的 thread-local 状态。
    initial_network_instance = _progress_step_instance("network", "running")

    email: str | None = None
    proxy_lease = None
    proxy_transport_failure = False
    proxy_cf_failure = False
    resume_rotation_profile_id = ""
    cf_rotation_profile_id = ""
    previous_cf_temporary_profile_deleted = False
    cf_failed_exit_ips: set[str] = set()
    cf_previous_cause: dict | None = None
    unknown_facts: dict[str, object] = {}
    diagnostic_result = None
    diagnostic_error = None
    call_options = None
    try:
        with _JobLogContext(log_file, task_id=job_id):
            from core.registration.dispatcher import run_registration
            from core.proxy.provider import acquire_registration_proxy, mask_endpoint, mask_ip, release_proxy

            def _bind_proxy_lease(lease) -> None:
                attempt_id = getattr(_THREAD_CTX, "attempt_id", None)
                if attempt_id is not None:
                    metadata = getattr(lease, "metadata", None)
                    if isinstance(metadata, dict):
                        metadata["attempt_id"] = int(attempt_id)
                db.update_job(
                    job_id,
                    proxy_provider=lease.provider,
                    proxy_status="leased",
                    proxy_endpoint=mask_endpoint(lease.endpoint),
                    proxy_exit_ip=mask_ip(lease.exit_ip) or "-",
                    proxy_region=lease.region or "-",
                    proxy_acquired_at=lease.acquired_at.isoformat(timespec="seconds"),
                    proxy_expires_at=lease.expires_at.isoformat(timespec="seconds") if lease.expires_at else "-",
                )
                # 库存由独立池提前维护；本任务只记录领取租约的时间。
                _persist_job_progress(
                    job_id,
                    "network",
                    state="success",
                    detail="网络线路已分配",
                )

            log_logger.info(f"[Job {job_id}] 开始注册任务")
            db.update_job(job_id, proxy_status="acquiring")
            proxy_progress_route = int(proxy_correlation["route_attempt_no"] or 1)
            proxy_progress_run = proxy_correlation.get("operation_run_id")

            def _proxy_progress(
                detail: str,
                *,
                _route=proxy_progress_route,
                _run=proxy_progress_run,
                _instance=initial_network_instance,
            ) -> None:
                _persist_job_progress(
                    job_id, "network", state="running", detail=detail,
                    route_attempt_no=_route, operation_run_id=_run,
                    step_instance_id=_instance,
                )

            proxy_lease = _acquire_registration_proxy_with_retries(
                acquire_proxy=acquire_registration_proxy,
                job_id=job_id,
                batch_id=proxy_batch_id,
                batch_size=proxy_batch_size,
                batch_workers=proxy_batch_workers,
                progress_callback=_proxy_progress,
                log_logger=log_logger,
                country=registration_country,
                timeout=_job_proxy_wait_timeout(current),
                **proxy_correlation,
            )
            _bind_proxy_lease(proxy_lease)
            _persist_job_progress(job_id, "email", state="running", detail="正在领取或复用注册邮箱")
            existing_password = ""
            existing_totp_secret = ""
            bound_profile_id = ""
            is_registration_retry = (
                is_retry_job
                and str(current.get("job_type") or "") == "registration"
            )
            root_email = ""
            child_email = ""
            reuses_original_email = False
            try:
                registration_root_id = int(current.get("root_job_id") or current.get("id") or job_id)
            except (TypeError, ValueError):
                registration_root_id = int(job_id)
            registration_acquisition_id = _registration_acquisition_id_for_root(registration_root_id)
            if is_registration_retry:
                root_job_id = int(current.get("root_job_id") or current.get("id") or job_id)
                root_job = current if root_job_id == job_id else db.get_job(root_job_id)
                if not root_job:
                    raise RuntimeError("重跑任务的根任务不存在，不能确认原邮箱来源或邮箱")
                try:
                    from core.email.provider import validate_email_source

                    root_source = validate_email_source(str(root_job.get("email_source") or ""))
                    child_source = validate_email_source(str(current.get("email_source") or ""))
                except ValueError:
                    raise RuntimeError("重跑任务的原邮箱来源不明确，不能切换来源或邮箱")
                if child_source != root_source:
                    raise RuntimeError("重跑任务邮箱来源与根任务不一致，不能切换来源或邮箱")
                root_email = str(root_job.get("email") or "").strip()
                child_email = str(current.get("email") or "").strip()
                if root_email and child_email and root_email.casefold() != child_email.casefold():
                    raise RuntimeError("重跑任务邮箱与根任务不一致，不能切换来源或邮箱")
                selected_source = root_source
                reuses_original_email = bool(root_email or child_email)
            else:
                selected_source = str(current.get("email_source") or "").strip()
                try:
                    from core.email.provider import validate_email_source

                    selected_source = validate_email_source(selected_source)
                except ValueError:
                    # 兼容改造前已经存在的多来源历史任务；新任务 API 不再允许这种值。
                    from core.email.provider import parse_email_sources

                    selected_source = parse_email_sources(selected_source)[0]
            from core.browser.roxy.profile_binding import account_profile_id
            bound_profile_id = account_profile_id(_account_for_job(current))
            if str(current.get("job_type") or "") == "registration_resume":
                resume_account = _enrich_account_registration_state(_account_for_job(current))
                email = str((resume_account or {}).get("email") or current.get("email") or "").strip()
                bound_profile_id = account_profile_id(resume_account)
                existing_password = _pending_registration_password(resume_account)
                if resume_account is None:
                    existing_password = _private_registration_resume_password(current)
                existing_totp_secret = str((resume_account or {}).get("totp_secret") or "").strip()
                if not email or not existing_password:
                    raise RuntimeError("待邮箱验证账号缺少邮箱或已保存账号密码，无法继续验证")
                from core.email.provider import require_email_resource_usable
                require_email_resource_usable(email, source=selected_source)
                if selected_source == "remail":
                    # registration_resume 也必须恢复根任务的原领取意图；否则
                    # wait_for_otp 会在重启后失去 service token，不能按邮箱猜测新订单。
                    _restore_remail_registration_resume_context(
                        email=email,
                        registration_root_id=registration_root_id,
                        acquisition_id=registration_acquisition_id,
                    )
                from core.registration.profile_utils import generate_random_birthday

                name = _random_display_name()
                birthday = generate_random_birthday()
                _persist_job_progress(
                    job_id,
                    "email",
                    state="success",
                    detail="已复用原任务邮箱和保存的账号密码",
                )
                log_logger.info("[Job %s] 继续验证已保存账号：account_id=%s", job_id, (resume_account or {}).get("id"))
            elif reuses_original_email:
                email = child_email or root_email
                if not email:
                    raise RuntimeError("重跑任务缺少原注册邮箱，不能改用其他邮箱")
                from core.registration.profile_utils import generate_random_birthday
                if selected_source == "remail":
                    # Remail 重跑只能按根任务稳定 acquisition_id 恢复原意图；
                    # 不按同邮箱搜索最新订单，也不在原意图缺失时新下单。
                    from core.email.remail.order_coordinator import RemailOrderCoordinator
                    from core.storage.email import remail_orders

                    intent = remail_orders.get_intent(registration_acquisition_id, private=True)
                    if not intent:
                        raise RuntimeError("重跑任务缺少原 Remail 领取意图，不能按邮箱猜测订单或重新下单")
                    if (
                        str(intent.get("owner_kind") or "") != "registration_root"
                        or str(intent.get("owner_id") or "") != str(registration_root_id)
                        or str(intent.get("acquisition_id") or "") != str(registration_acquisition_id)
                    ):
                        raise RuntimeError("原 Remail 领取意图与注册根任务不匹配，不能继续")
                    coordinator = RemailOrderCoordinator()
                    durable_account = coordinator._account_from_intent(intent)
                    if not durable_account and str(intent.get("supplier_identity_ref") or "") != coordinator._supplier_ref():
                        raise RuntimeError("原 Remail 订单供应商身份与当前配置不匹配，不能继续")
                    from core.email.provider import restore_existing_remail_order
                    account = restore_existing_remail_order(intent)
                    if str(account.email or "").strip().casefold() != email.casefold():
                        raise RuntimeError("原 Remail 订单邮箱与注册根任务不匹配，不能继续")
                    email = account.email
                else:
                    from core.email.provider import restore_email_context

                    restore_email_context(
                        email,
                        source=selected_source,
                        purpose="registration_retry",
                    )
                name = _random_display_name()
                birthday = generate_random_birthday()
                _persist_job_progress(
                    job_id,
                    "email",
                    state="success",
                    detail="已复用原任务邮箱，不会改领新邮箱",
                )
            else:
                from core.email.derivation import use_policy

                frozen_policy = registration_options_for_job(current).get("email_derivation", {"enabled": False})
                with use_policy(frozen_policy):
                    acquisition = {
                        "owner_kind": "registration_root", "owner_id": registration_root_id,
                        "acquisition_id": registration_acquisition_id,
                    }
                    email, name, birthday = _prepare_registration_args(
                        selected_source, batch_id=batch_id, job_id=job_id, **acquisition,
                    )
            from core.email.provider import remember_email_source

            remember_email_source(email, selected_source)
            bind_registration_email(
                email,
                email_source=selected_source,
                root_job_id=int(current.get("root_job_id") or job_id),
            )
            db.update_job(job_id, email=email)
            if reuses_original_email and not existing_password:
                attempt_id = getattr(_THREAD_CTX, "attempt_id", None)
                if attempt_id is not None:
                    from core.storage import registration
                    private_resume = registration.get_private_resume_context(int(attempt_id), email=email)
                    existing_password = str(private_resume.get("password") or "").strip()
            if not existing_password:
                if not reuses_original_email:
                    _persist_job_progress(job_id, "email", state="success", detail=f"已从 {selected_source} 领取邮箱")
            check_stop_requested()
            retry_attempt = 0
            from core.network.protocol_traffic import correlation_context
            from core.registration.route_recovery import (
                RegistrationRouteCoordinator, registration_route_recovery, result_route_failure,
            )

            route_scopes = None
            roxy_route_state = None
            roxy_route_profile = ""

            def _begin_recovery_route(reason):
                next_route_no = db.begin_job_route_attempt(
                    job_id, retry_kind="proxy_rotation", retry_reason=reason,
                )
                proxy_correlation["route_attempt_no"] = int(next_route_no)
                _bind_progress_route_context(next_route_no)
                db.update_job(job_id, proxy_status="acquiring", error=f"线路恢复：{reason}")
                _persist_job_progress(job_id, "network", state="running", detail=f"{reason}，正在更换线路")
                return next_route_no

            def _acquire_recovery_route(*, excluded_exit_ip, route_attempt_no):
                return _acquire_registration_proxy_with_retries(
                    acquire_proxy=acquire_registration_proxy, job_id=job_id, batch_id=None,
                    batch_size=1, batch_workers=1, country=registration_country,
                    progress_callback=lambda detail: _persist_job_progress(
                        job_id, "network", state="running", detail=detail,
                        route_attempt_no=route_attempt_no,
                    ),
                    log_logger=log_logger, excluded_exit_ip=excluded_exit_ip,
                    timeout=_job_proxy_wait_timeout(current),
                    **proxy_correlation,
                )

            def _recovery_lease_ready(lease, route_no):
                _bind_proxy_lease(lease)
                facts = registration_fact_context()
                from core.storage import registration

                registration.authorize_route_resume(
                    int(facts["attempt_id"]), email=email, run_id=int(facts["run_id"]),
                    execution_id=facts["execution_id"],
                    previous_route_no=int(route_no) - 1, route_attempt_no=int(route_no),
                )
                if route_scopes is not None:
                    route_scopes.enter_context(correlation_context(
                        **proxy_correlation, proxy_lease_id=lease.lease_id,
                        registration_attempt_id=facts["attempt_id"], registration_run_id=facts["run_id"],
                    ))

            route_coordinator = RegistrationRouteCoordinator(
                proxy_lease, limit=_registration_proxy_retry_limit(), delay=_registration_proxy_retry_delay(),
                acquire=_acquire_recovery_route, release=release_proxy, check_stop=check_stop_requested,
                begin_route=_begin_recovery_route, on_lease=_recovery_lease_ready,
            )

            def _rotate_current_route(failure, current_proxy):
                nonlocal proxy_lease, retry_attempt, proxy_transport_failure, proxy_cf_failure
                try:
                    return route_coordinator(failure, current_proxy)
                finally:
                    proxy_lease = route_coordinator.lease
                    retry_attempt = route_coordinator.used
                    proxy_transport_failure = route_coordinator.current_lease_transport_failure
                    proxy_cf_failure = False

            while True:
                check_stop_requested()
                # A missing bound Profile may be replaced during the previous
                # attempt. Re-read the durable account row before a proxy
                # retry so the next attempt opens that replacement instead of
                # retrying the stale Profile ID.
                bound_profile_id = account_profile_id(_account_for_job(current))
                if resume_rotation_profile_id:
                    if bound_profile_id and str(bound_profile_id) != resume_rotation_profile_id:
                        raise RuntimeError("request_unknown: 换线后的账号环境绑定已变化，保留原 Attempt")
                    bound_profile_id = resume_rotation_profile_id
                if cf_rotation_profile_id:
                    if bound_profile_id and str(bound_profile_id) != cf_rotation_profile_id:
                        raise RuntimeError("request_unknown: CF换线后的账号环境绑定已变化，保留原 Attempt")
                    bound_profile_id = cf_rotation_profile_id
                if roxy_route_profile:
                    bound_profile_id = roxy_route_profile
                call_options = dict(registration_options_for_job(current))
                # 仅本轮调用使用；不能写回任务快照或全局配置，也不能继承用户输入。
                call_options.pop("_resume_proxy_rotation", None)
                call_options.pop("_roxy_cf_proxy_rotation", None)
                call_options.pop("_roxy_route_recovery", None)
                if roxy_route_state is not None:
                    call_options["_roxy_route_recovery"] = roxy_route_state
                    from core.storage import registration
                    private = registration.get_private_resume_context(
                        int(registration_fact_context()["attempt_id"]), email=email,
                    )
                    existing_password = private.get("password") or existing_password
                if str(current.get("job_type") or "") == "registration_resume":
                    call_options["_resume_proxy_rotation"] = {
                        **registration_fact_context(),
                        "retry_available": retry_attempt < route_coordinator.limit,
                        "reopen_profile_id": resume_rotation_profile_id,
                    }
                if (_job_uses_local_roxy_snapshot(current)
                        and str(current.get("job_type") or "") in {"registration", "registration_resume"}):
                    call_options["_roxy_cf_proxy_rotation"] = {
                        **registration_fact_context(),
                        "retry_available": retry_attempt < route_coordinator.limit,
                        "reopen_profile_id": cf_rotation_profile_id,
                        "previous_cf_temporary_profile_deleted": previous_cf_temporary_profile_deleted,
                    }
                with correlation_context(**{**proxy_correlation,
                        "proxy_lease_id": getattr(proxy_lease, "lease_id", None),
                        "route_attempt_no": proxy_correlation["route_attempt_no"],
                        "registration_attempt_id": getattr(_THREAD_CTX, "attempt_id", None),
                        "registration_run_id": getattr(_THREAD_CTX, "run_id", None)}), ExitStack() as active_scopes:
                    route_scopes = active_scopes
                    try:
                        roxy_budget_exhausted = (
                            call_options.get("registration_driver") == "roxy"
                            and route_coordinator.used >= route_coordinator.limit
                        )
                        with registration_route_recovery(None if roxy_budget_exhausted else _rotate_current_route):
                            result = run_registration(
                                email=email, name=name, birthday=birthday, proxy=proxy_lease.proxy_url,
                                existing_password=existing_password or None,
                                existing_totp_secret=existing_totp_secret or None,
                                profile_id=bound_profile_id or None,
                                registration_options=call_options, email_source=selected_source,
                            )
                    finally:
                        route_scopes = None
                route_coordinator.observe_result(result)
                current_failure = result_route_failure(result)
                if (current_failure is not None and isinstance(result, dict)
                        and result.get("route_recovery_ready") is True
                        and result.get("route_recovery_state") is not None):
                    recovered_lease = _rotate_current_route(current_failure, proxy_lease.proxy_url)
                    if recovered_lease is None:
                        break
                    roxy_route_state = result["route_recovery_state"]
                    roxy_route_profile = str(result.get("route_recovery_profile_id") or "")
                    continue
                proxy_transport_failure = (
                    _confirmed_registration_proxy_transport_failure(result)
                    or route_coordinator.current_lease_transport_failure
                )
                proxy_cf_failure = _confirmed_registration_cf_proxy_failure(
                    result, current, email=email, fact_context=registration_fact_context(),
                )
                cf_retry_permitted = _confirmed_registration_cf_proxy_rotation(
                    result, current, email=email, fact_context=registration_fact_context(),
                )
                if (cf_retry_permitted and bound_profile_id
                        and result["cf_proxy_rotation_profile_id"].strip() != str(bound_profile_id)):
                    cf_retry_permitted = False
                if proxy_cf_failure:
                    retry_with_new_proxy = cf_retry_permitted and retry_attempt < _registration_proxy_retry_limit()
                elif str(current.get("job_type") or "") == "registration_resume":
                    retry_with_new_proxy = _should_retry_registration_resume_with_new_proxy(
                        result, current, retry_attempt, existing_password=existing_password,
                    )
                else:
                    retry_with_new_proxy = _should_retry_registration_with_new_proxy(result, proxy_lease, retry_attempt)
                retry_with_new_proxy = retry_with_new_proxy and retry_attempt < route_coordinator.limit
                if not retry_with_new_proxy:
                    if isinstance(result, dict):
                        from dataclasses import asdict
                        failure = result_route_failure(result)
                        if failure is not None:
                            unknown_facts.update({
                                "route_failure": asdict(failure),
                                **({"cause_code": result["cause_code"]}
                                   if isinstance(result.get("cause_code"), str)
                                   and result["cause_code"] in REGISTRATION_REQUEST_UNKNOWN_CAUSE_CODES else {}),
                            })
                    break

                if proxy_cf_failure:
                    cf_previous_cause = {
                        "cause_code": result.get("cause_code"),
                        "cause_diagnostics": dict(result.get("cause_diagnostics") or {}),
                    }
                    exit_ip = str(getattr(proxy_lease, "exit_ip", "") or "").strip()
                    if not exit_ip:
                        result = _cf_proxy_new_ip_unverified_result(
                            result, previous_ip_present=False, new_ip_present=False, repeated_ip=False,
                        )
                        log_logger.warning("[Job %s] CF旧出口IP未知，无法核验换线差异，停止本轮内部换线", job_id)
                        break
                    resume_rotation_profile_id = ""
                    cf_rotation_profile_id = result["cf_proxy_rotation_profile_id"].strip()
                    previous_cf_temporary_profile_deleted = not bool(cf_rotation_profile_id)
                    cf_failed_exit_ips.add(exit_ip)
                else:
                    # 重开许可只描述上一轮实际关闭的环境，不能混用更早的CF删除事实。
                    cf_rotation_profile_id = ""
                    previous_cf_temporary_profile_deleted = False
                    if str(current.get("job_type") or "") == "registration_resume":
                        resume_rotation_profile_id = result["resume_proxy_rotation_profile_id"].strip()

                retry_attempt += 1
                route_coordinator.used = retry_attempt
                retry_label = "Cloudflare挑战" if proxy_cf_failure else "代理线路瞬时失败"
                retry_error = "auth_cloudflare_challenge: 邮箱认证入口遭Cloudflare挑战" if proxy_cf_failure else str((result or {}).get("error") or "代理线路瞬时失败")[:220]
                log_logger.warning(
                    "[Job %s] 注册遇到%s，释放旧线路并换线重试 (%s/%s): %s",
                    job_id,
                    retry_label,
                    retry_attempt,
                    _registration_proxy_retry_limit(),
                    retry_error,
                )
                previous_exit_ip = str(getattr(proxy_lease, "exit_ip", "") or "").strip()
                release_proxy(
                    proxy_lease, reason="auth_cloudflare_challenge" if proxy_cf_failure else f"registration_proxy_retry_{retry_attempt}",
                    fault=proxy_cf_failure or proxy_transport_failure,
                )
                proxy_lease = None
                route_coordinator.lease = None
                proxy_transport_failure = False
                proxy_cf_failure = False
                db.update_job(
                    job_id,
                    proxy_status="acquiring",
                    error=f"{retry_label}，准备换线重试: {retry_error}",
                )
                next_route_no = db.begin_job_route_attempt(
                    job_id,
                    retry_kind="proxy_rotation",
                    retry_reason=retry_error,
                )
                _bind_progress_route_context(next_route_no)
                _persist_job_progress(
                    job_id,
                    "network",
                    state="running",
                    detail=f"{retry_label}，正在更换代理重试 ({retry_attempt}/{_registration_proxy_retry_limit()})",
                )
                retry_network_instance = _progress_step_instance("network", "running")
                retry_delay = _registration_proxy_retry_delay()
                if retry_delay:
                    time.sleep(retry_delay)
                check_stop_requested()
                retry_proxy_correlation = dict(proxy_correlation)
                retry_proxy_correlation["route_attempt_no"] = int(next_route_no)
                proxy_correlation["route_attempt_no"] = int(next_route_no)
                proxy_progress_route = int(next_route_no)
                proxy_progress_run = proxy_correlation.get("operation_run_id")

                def _retry_proxy_progress(
                    detail: str,
                    *,
                    _route=proxy_progress_route,
                    _run=proxy_progress_run,
                    _instance=retry_network_instance,
                ) -> None:
                    _persist_job_progress(
                        job_id, "network", state="running", detail=detail,
                        route_attempt_no=_route, operation_run_id=_run,
                        step_instance_id=_instance,
                    )

                proxy_lease = _acquire_registration_proxy_with_retries(
                    acquire_proxy=acquire_registration_proxy,
                    job_id=job_id,
                    # 换线仍向同一个独立池申请，供应商细节不进入任务循环。
                    batch_id=None,
                    batch_size=1,
                    batch_workers=1,
                    progress_callback=_retry_proxy_progress,
                    log_logger=log_logger,
                    retry_kind="proxy_rotation_acquisition",
                    country=registration_country,
                    excluded_exit_ip=previous_exit_ip,
                    timeout=_job_proxy_wait_timeout(current),
                    **retry_proxy_correlation,
                )
                if cf_failed_exit_ips:
                    new_exit_ip = str(getattr(proxy_lease, "exit_ip", "") or "").strip()
                    if not new_exit_ip or new_exit_ip in cf_failed_exit_ips:
                        release_proxy(proxy_lease, reason="auth_cloudflare_challenge", fault=True)
                        proxy_lease = None
                        db.update_job(job_id, proxy_status="released")
                        result = _cf_proxy_new_ip_unverified_result(
                            result, previous_ip_present=True, new_ip_present=bool(new_exit_ip),
                            repeated_ip=new_exit_ip in cf_failed_exit_ips,
                            previous_cause=cf_previous_cause,
                        )
                        log_logger.warning("[Job %s] CF换线未获得可核验的新出口IP，停止本轮内部换线", job_id)
                        break
                _bind_proxy_lease(proxy_lease)
                route_coordinator.lease = proxy_lease
                _persist_job_progress(
                    job_id,
                    "email",
                    state="running",
                    detail="新线路已就绪，将继续使用原注册邮箱",
                )
                if not existing_password:
                    _persist_job_progress(
                        job_id,
                        "email",
                        state="success",
                        detail="换线重试继续使用原注册邮箱，不会改领新邮箱",
                    )
                else:
                    _persist_job_progress(
                        job_id,
                        "email",
                        state="success",
                        detail="换线重试继续使用已保存账号邮箱",
                    )
            diagnostic_result = result
            if isinstance(result, dict):
                from dataclasses import asdict
                # 所有终态都保存当前诊断；是否未知仍由本次结果单独决定。
                final_facts = _registration_request_unknown_facts(result)
                final_facts.pop("outcome", None)
                unknown_facts.update(final_facts)
                # 原线路失败属于审计事实；关闭失败只撤销恢复许可，不抹掉原原因。
                final_failure = result_route_failure(result)
                if final_failure is not None:
                    unknown_facts["route_failure"] = asdict(final_failure)
                cause = result.get("cause_code")
                if isinstance(cause, str) and cause in REGISTRATION_REQUEST_UNKNOWN_CAUSE_CODES:
                    unknown_facts["cause_code"] = cause
            # Codex 失败时注册账号可能已经创建并保存。代理地区属于账号注册事实，
            # 不能只在整项任务 success 时落库，否则后续补跑/查套餐无法稳定沿用地区。
            if isinstance(result, dict) and result.get("account_id") and proxy_lease is not None:
                db.update_account_registration_proxy(
                    int(result.get("account_id")),
                    provider=proxy_lease.provider,
                    region=proxy_lease.region,
                )
            result_is_dict = isinstance(result, dict)
            confirmed_unusable = _confirmed_postprocess_email_unusable(result)
            if is_stop_requested(job_id) and confirmed_unusable is None:
                # run_registration 正常返回前，各注册驱动已经完成邮箱状态收口。
                # 这里不能再次释放：失败邮箱可能已经被下一任务重新领取，二次释放
                # 会把别的线程正在使用的租约错误改回 available。
                db.finish_job_progress(job_id, success=False, detail="用户手动停止", failure_state="stopped")
                db.update_job(
                    job_id,
                    status="stopped",
                    error="用户手动停止",
                    completed_at=_now_iso(),
                )
                log_logger.warning(f"[Job {job_id}] 已按用户请求停止")
                return
            registration_succeeded = bool(
                result_is_dict
                and registration_result_status(result) == "success"
            )
            partial_success = bool(
                registration_succeeded
                and (
                    result.get("partial_success")
                    or result.get("postprocess_success") is False
                    or not result.get("success")
                )
            )
            if confirmed_unusable is not None:
                result_email = str(result.get("email") or email or "").strip()
                unusable_code = str(confirmed_unusable.get("account_unusable_error_code") or "").strip()
                unusable_message = str(
                    confirmed_unusable.get("message") or result.get("error") or "账号已明确永久失效"
                ).strip()
                unusable_reason = (
                    f"{unusable_code}: {unusable_message}"
                    if unusable_code and unusable_code.casefold() not in unusable_message.casefold()
                    else unusable_message
                )
                persisted_err = _persisted_result_error(result, unusable_reason)
                _mark_job_email_permanently_unusable(
                    result_email,
                    unusable_reason,
                    source=selected_source,
                )
                _mark_registration_attempt_deactivated(
                    result.get("account_id"),
                    unusable_message,
                    error_code=unusable_code or None,
                )
                db.finish_job_progress(job_id, success=False, detail=persisted_err[:300])
                db.update_job(
                    job_id,
                    status="failed",
                    email=result.get("email"),
                    account_id=result.get("account_id"),
                    error=persisted_err,
                    completed_at=_now_iso(),
                )
                log_logger.error("[Job %s] Codex 明确确认账号永久失效: %s", job_id, unusable_reason)
            elif registration_succeeded:
                _mark_registration_result(result)
                warning = _persisted_result_error(result, result.get("error"))
                registration_pending = bool(
                    not result.get("success")
                    and result.get("account_id")
                    and (
                        result.get("registration_pending")
                        or not str(result.get("access_token") or "").strip()
                    )
                )
                if not registration_pending:
                    completed_email = str(result.get("email") or email or "").strip()
                    completed_account_id = int(result.get("account_id")) if result.get("account_id") else None
                    _mark_completed_registration_email(
                        completed_email,
                        completed_account_id,
                        resumed=str(current.get("job_type") or "") == "registration_resume",
                        source=selected_source,
                    )
                if registration_pending:
                    # 密码已经保存只能说明账号进入了“待邮箱验证”，不能把当前
                    # 验证码节点及后续未执行节点涂成绿色。先保留真实失败节点，
                    # finish_job_progress 再把从未上报的后续节点收口为 skipped。
                    progress = db.get_job(job_id) or {}
                    failed_stage = str(progress.get("progress_stage") or "email_otp")
                    if failed_stage not in {key for key, _label in db.JOB_PROGRESS_STAGES} or failed_stage == "complete":
                        failed_stage = "email_otp"
                    _persist_job_progress(
                        job_id,
                        failed_stage,
                        state="failed",
                        detail=(warning or "账号已保存，邮箱验证尚未完成")[:300],
                    )
                db.finish_job_progress(job_id, success=True)
                final_status = "partial_success" if partial_success else "success"
                db.update_job(
                    job_id,
                    status=final_status,
                    email=result.get("email"),
                    account_id=result.get("account_id"),
                    # A successful later route must not retain the transient
                    # proxy/browser error that triggered its automatic retry.
                    error=warning,
                    completed_at=_now_iso(),
                )
                if partial_success:
                    if registration_pending:
                        log_logger.warning(
                            "[Job %s] 密码已提交并保存恢复检查点，远端结果待确认: %s",
                            job_id,
                            warning or "请继续登录同一账号完成邮箱验证",
                        )
                    else:
                        log_logger.warning(
                            "[Job %s] 注册主体成功，后置步骤部分未完成: %s",
                            job_id,
                            warning or "请查看 Codex/2FA 子步骤",
                        )
                else:
                    log_logger.info(f"[Job {job_id}] 成功: {result.get('email')}")
            else:
                # 注意：失败也可能伴随 account_id（如 Codex 失败但账号已注册成功）
                err = (result or {}).get("error") if isinstance(result, dict) else "unknown"
                persisted_err = _persisted_result_error(result, err)
                result_email = (result or {}).get("email") if isinstance(result, dict) else None
                request_unknown = bool(isinstance(result, dict) and result.get("request_unknown"))
                manual_reconcile = bool(isinstance(result, dict) and result.get("manual_reconcile"))
                pre_account_transport_failure = _is_pre_account_transport_failure(result)
                email_submission_unconfirmed = bool(result_is_dict and result.get("email_submission_unconfirmed"))
                if request_unknown and not pre_account_transport_failure and not email_submission_unconfirmed:
                    unknown_facts.update(_registration_request_unknown_facts(result))
                    _mark_registration_request_unknown(
                        str(err or "密码提交结果待确认"), facts=unknown_facts,
                    )
                if manual_reconcile:
                    _mark_registration_manual_reconcile(
                        str(err or "远端账号已存在，需要人工协调"),
                        detail={"next_action": "account_reconcile", "remote_identity": "existing"},
                    )
                if result_is_dict and result.get("registration_pending"):
                    progress = db.get_job(job_id) or {}
                    failed_stage = str(progress.get("progress_stage") or "email_otp")
                    if failed_stage not in {key for key, _label in db.JOB_PROGRESS_STAGES} or failed_stage == "complete":
                        failed_stage = "email_otp"
                    _persist_job_progress(job_id, failed_stage, state="failed", detail=persisted_err[:300])
                try:
                    from core.registration.debug import capture_current_failure
                    capture_current_failure(str(err)[:1000])
                except Exception:
                    logger.exception("[Job %s] 保存失败诊断现场失败", job_id)
                db.finish_job_progress(job_id, success=False, detail=persisted_err[:300])
                db.update_job(
                    job_id,
                    status=registration_result_status(result),
                    email=result_email,
                    account_id=(result or {}).get("account_id") if isinstance(result, dict) else None,
                    error=persisted_err,
                    completed_at=_now_iso(),
                )
                email_to_handle = str(result_email or email or "").strip()
                _retain_job_email(
                    email_to_handle,
                    str(err),
                    source=selected_source,
                )
                if manual_reconcile or request_unknown:
                    log_logger.warning("[Job %s] 注册未确认成功，按失败收口；保留原邮箱和恢复断点供重跑: %s", job_id, err)
                else:
                    log_logger.error(f"[Job {job_id}] 失败: {err}")
    except RemailOrderUncertain as exc:
        diagnostic_error = exc
        # 邮箱供应商可能已经扣款；即使尚未取得地址，也不能按普通失败重新下单。
        message = "Remail 邮箱订单结果待核验，请先核对原订单，禁止直接重试下单"
        safe_details = exc.safe_details()
        unknown_facts = {
            "outcome": "request_unknown",
            "cause_code": "remail_order_request_unknown",
            "safe_details": safe_details,
        }
        db.finish_job_progress(job_id, success=False, detail=message)
        db.update_job(
            job_id,
            status="request_unknown",
            error=f"request_unknown: {message}",
            completed_at=_now_iso(),
        )
        log_logger.warning("[Job %s] %s", job_id, message)
    except StopRequested as exc:
        _retain_job_email(email, str(exc), source=str(current.get("email_source") or "") or None)
        db.finish_job_progress(job_id, success=False, detail="用户手动停止", failure_state="stopped")
        log_logger.warning(f"[Job {job_id}] 已停止: {exc}")
        db.update_job(
            job_id,
            status="stopped",
            error="用户手动停止",
            completed_at=_now_iso(),
        )
    except Exception as exc:
        diagnostic_error = exc
        err_text = f"{type(exc).__name__}: {exc}"
        try:
            from core.registration.debug import capture_current_failure
            capture_current_failure(err_text[:1000])
        except Exception:
            logger.exception("[Job %s] 保存失败诊断现场失败", job_id)
        _retain_job_email(email, err_text, source=str(current.get("email_source") or "") or None)
        if getattr(exc, "request_unknown", False):
            db.finish_job_progress(job_id, success=False, detail="Butler 邮箱领取结果待核验，保留原领取意图")
            db.update_job(job_id, status="request_unknown", error=err_text[:500], completed_at=_now_iso())
            return
        if is_stop_requested(job_id):
            log_logger.warning(f"[Job {job_id}] 停止中捕获异常，按停止处理: {type(exc).__name__}: {exc}")
            db.finish_job_progress(job_id, success=False, detail="用户手动停止", failure_state="stopped")
            db.update_job(
                job_id,
                status="stopped",
                error="用户手动停止",
                completed_at=_now_iso(),
            )
            return
        log_logger.exception(f"[Job {job_id}] 异常")
        db.finish_job_progress(job_id, success=False, detail=err_text[:300])
        db.update_job(
            job_id,
            status="failed",
            proxy_status="failed" if proxy_lease is None else "leased",
            error=f"{type(exc).__name__}: {exc}"[:500],
            completed_at=_now_iso(),
        )
    finally:
        mark_execution_state("cleaning")
        final_job = db.get_job(job_id) or {}
        final_status = str(final_job.get("status") or "failed").strip().lower()
        if final_status not in {"queued", "running", "success", "partial_success", "failed", "stopped", "cancelled", "interrupted", "request_unknown", "manual_reconcile"}:
            final_status = "failed"
        if final_status in {"queued", "running"}:
            final_status = "failed"
            # 工作线程若在写终态前退出，Run 收口不能只改内存变量：任务行也必须
            # 从 running 落成 interrupted，否则前端会永远显示“运行中”。
            try:
                db.transition_job_status(
                    job_id, ("queued", "running"), "failed",
                    error="worker_interrupted: 工作线程未写入终态，已由收口兜底",
                    completed_at=_now_iso(),
                )
            except Exception:
                logger.exception("[Job %s] 兜底工作线程终态失败", job_id)
            final_job = db.get_job(job_id) or final_job
        from core.registration.failure_diagnostics import registration_observed_driver

        diagnostic_driver = registration_observed_driver(
            (call_options or {}).get("registration_driver"), existing_password if call_options is not None else None,
        )
        _finish_registration_run(
            final_status,
            error_message=str(final_job.get("error") or "")[:2000] or None,
            result_summary={
                "job_id": job_id, "status": final_status,
                **unknown_facts,
            },
            diagnostic_result=diagnostic_result,
            diagnostic_driver=diagnostic_driver,
            diagnostic_error=diagnostic_error,
            route_attempt_no=final_job.get("route_attempt_no"),
        )
        if proxy_lease is not None:
            try:
                from core.proxy.provider import release_proxy

                if proxy_cf_failure:
                    release_proxy(proxy_lease, reason="auth_cloudflare_challenge", fault=True)
                elif proxy_transport_failure:
                    release_proxy(proxy_lease, reason="transport_failure", fault=True)
                else:
                    release_proxy(proxy_lease, reason=str(final_job.get("status") or "completed"))
                db.update_job(job_id, proxy_status="released")
            except Exception:
                logger.exception("[Job %s] 释放代理租约失败", job_id)
        if proxy_batch_id:
            try:
                from core.proxy.provider import finalize_registration_proxy_batch

                finalize_registration_proxy_batch(proxy_batch_id)
            except Exception:
                logger.exception("[Job %s] 收口注册代理批次失败", job_id)
        _deactivate_job(job_id)


def _run_codex_retry_job(
    job_id: int,
    log_file: str,
    email: str,
    account_id: int,
    account_task_id: int | None = None,
) -> None:
    """把 Codex 补跑作为标准任务执行，并复用任务状态、日志和停止入口。"""
    _activate_job(job_id)
    try:
        current = db.get_job(job_id)
    except Exception:
        _deactivate_job(job_id)
        raise
    if not current or current.get("status") == "cancelled":
        account_task_store.finish_task(
            account_task_id,
            status="cancelled",
            message="注册重试任务已取消，Codex 补跑未执行",
        )
        codex_retry_service.release(email)
        _deactivate_job(job_id)
        return

    try:
        claimed = _claim_job_for_worker(job_id)
    except Exception:
        _deactivate_job(job_id)
        raise
    if not claimed:
        latest = db.get_job(job_id) or {}
        if latest.get("status") == "stopping":
            db.transition_job_status(
                job_id,
                ("stopping",),
                "stopped",
                completed_at=_now_iso(),
                error="用户手动停止",
            )
        account_task_store.finish_task(
            account_task_id,
            status="cancelled",
            message="注册重试任务未启动，已取消",
        )
        codex_retry_service.release(email)
        _deactivate_job(job_id)
        return
    _ensure_registration_run_context(db.get_job(job_id) or current)
    _bind_progress_route_context((db.get_job(job_id) or current).get("route_attempt_no") or 1)
    for stage, _label in db.JOB_PROGRESS_STAGES:
        if stage not in {"codex", "complete"}:
            _persist_job_progress(job_id, stage, state="skipped", detail="Codex 补跑任务")
    _persist_job_progress(job_id, "codex", state="running", detail="正在补跑 Codex 授权")
    try:
        result = codex_retry_service.run_worker(
            email,
            clear_log=False,
            target_log_path=log_file,
            task_id=account_task_id,
            task_trigger="registration_job_retry",
        )
        now_iso = _now_iso()
        proxy_fields = {}
        if result.get("proxy_provider"):
            proxy_fields = {
                "proxy_provider": result.get("proxy_provider"),
                "proxy_region": result.get("proxy_region") or "-",
                "proxy_status": "released",
            }
        if is_stop_requested(job_id) or result.get("status") == "stopped":
            db.finish_job_progress(job_id, success=False, detail=str(result.get("message") or "用户手动停止")[:300], failure_state="stopped")
            db.update_job(job_id, status="stopped", email=email, account_id=account_id, error=str(result.get("message") or "用户手动停止")[:500], completed_at=now_iso, **proxy_fields)
        elif result.get("ok"):
            _persist_job_progress(job_id, "codex", state="success", detail="Codex 补跑已确认完成")
            db.finish_job_progress(job_id, success=True)
            db.update_job(
                job_id,
                status="success",
                email=email,
                account_id=account_id,
                completed_at=now_iso,
                **proxy_fields,
            )
        else:
            db.finish_job_progress(job_id, success=False, detail=str(result.get("message") or "Codex 补跑失败")[:300])
            db.update_job(
                job_id,
                status="failed",
                email=email,
                account_id=account_id,
                error=str(result.get("message") or "Codex 补跑失败")[:500],
                completed_at=now_iso,
                **proxy_fields,
            )
    except Exception as exc:
        db.finish_job_progress(job_id, success=False, detail=f"{type(exc).__name__}: {exc}"[:300])
        db.update_job(
            job_id,
            status="failed",
            error=f"{type(exc).__name__}: {exc}"[:500],
            completed_at=_now_iso(),
        )
        codex_retry_service.release(email)
        logger.exception("[Job %s] Codex 补跑异常", job_id)
    finally:
        mark_execution_state("cleaning")
        final_job = db.get_job(job_id) or {}
        final_status = str(final_job.get("status") or "failed").strip().lower()
        if final_status in {"queued", "running"} or final_status not in {
            "success", "partial_success", "failed", "stopped", "cancelled", "interrupted", "request_unknown", "manual_reconcile"
        }:
            final_status = "failed"
        _finish_registration_run(
            final_status,
            error_message=str(final_job.get("error") or "")[:2000] or None,
            result_summary={"job_id": job_id, "action": "retry_codex", "status": final_status},
        )
        _deactivate_job(job_id)


def _submit_registration_account_setup(
    source: dict, account: dict, snapshot: dict, *, debug_enabled: bool = False,
    _followups: list["RetryFollowup"] | None = None,
    _root: dict | None = None, _attempt: dict | None = None,
) -> dict | None:
    """原注册缺项交给原生账号 Run，执行器负责真实账号租约和重启恢复。"""
    from config.account import completion_settings
    from core.accounts.password_evidence import password_is_confirmed
    from core.operations import task_gateway
    from core import operation_task_store
    from core.runtime.capabilities import account_setup_unavailable

    base_settings = completion_settings()
    setting_keys = {
        "password_enabled", "twofa_enabled", "plan_check_enabled", "password_driver",
        "twofa_driver", "plan_check_driver", "password_proxy_mode", "twofa_proxy_mode",
        "plan_check_proxy_mode", "twofa_browser_fallback_enabled", "twofa_protocol_reauth_enabled",
        "protocol_version", "auth_password_email_fallback", "auth_raw_context_enabled",
    }
    settings = {key: value for key, value in base_settings.items() if key in setting_keys}
    driver = str(snapshot.get("registration_driver") or "protocol_oss_2")
    protocol_account = driver in {"protocol_oss_2", "sentinel_rs"}
    password_required = protocol_account or bool(snapshot.get("password_enabled", True))
    twofa_required = bool(snapshot.get("twofa_enabled", True))
    plan_required = bool(snapshot.get("plan_check_enabled", True))
    settings.update(
        password_enabled=password_required, twofa_enabled=twofa_required,
        plan_check_enabled=plan_required,
        password_driver="protocol" if protocol_account else "roxy",
        twofa_driver="protocol" if protocol_account else str(snapshot.get("twofa_driver") or "browser"),
    )
    steps = set()
    if password_required and not password_is_confirmed(account):
        steps.add("password")
    if twofa_required and not _account_twofa_ready(account):
        steps.add("twofa")
    if plan_required and not _account_plan_ready(account):
        steps.add("plan_check")
    if not steps:
        return {"ok": True, "created": False, "reused": True, "ready": True,
                "source_job_id": int(source["id"]), "retry_action": "twofa",
                "message": "账号已满足原注册密码、套餐和 2FA 要求", "job": source}
    unavailable = account_setup_unavailable(steps, settings)
    if unavailable:
        return {"ok": False, "status": 503, **unavailable}
    source_id = f"registration-account-setup:{int(source['id'])}"
    data = {
        "steps": sorted(steps), "required_steps": sorted(steps),
        "task_trigger": "registration_job_retry", "source_job_id": int(source["id"]),
        "registration_attempt_id": source.get("attempt_id"), "debug_enabled": bool(debug_enabled),
        "proxy_country_override": snapshot.get("retry_proxy_country_override") if driver == "roxy" else None,
    }
    captured = task_gateway.normalize_config_snapshot(settings, allowlist=tuple(settings))
    if _followups is not None:
        from core.storage.registration.retry_followups import RetryFollowup

        _followups.append(RetryFollowup(
            source=source, account=account, action="twofa", config_snapshot=captured,
            config_allowlist=tuple(captured), data=data, trigger="registration_job_retry",
            root=_root, attempt=_attempt,
        ))
        return None
    existing = operation_task_store.find_task_by_source("webui_runtime", source_id)
    parent = operation_task_store.find_task_by_source(
        "registration_jobs", str(source["id"]), include_runs=True,
    )
    if existing:
        existing = operation_task_store.get_task(int(existing["id"]), include_events=False) or existing
        if existing.get("status") in {"queued", "running", "cancelling", "settling", "waiting"}:
            runs = existing.get("runs") or []
            run_data = (runs[-1].get("data") or {}) if runs else existing.get("data") or {}
            active_settings = run_data.get("config_snapshot") or {}
            if (active_settings.get("password_driver") != settings["password_driver"]
                    or active_settings.get("twofa_driver") != settings["twofa_driver"]
                    or run_data.get("proxy_country_override") != data["proxy_country_override"]):
                return {"ok": False, "status": 409, "error": "原账号已有其他驱动或国家的配置任务，不能中途切换"}
            queued = {"accepted": True, "task_id": existing["id"], "run_id": existing.get("last_run_id"), "reused": True}
        else:
            try:
                run = operation_task_store.retry_runtime_task(
                    int(existing["id"]), trigger="registration_job_retry",
                    data={**data, "config_snapshot": captured},
                    expected_previous_run_id=existing.get("last_run_id"),
                )
            except (LookupError, ValueError) as exc:
                return {"ok": False, "status": 409, "error": str(exc)}
            except Exception as exc:
                if getattr(exc, "sqlstate", None) == "23505":
                    return {"ok": False, "accepted": False, "busy": True, "status": 409,
                            "error": "账号已有其它操作正在执行，本次密码缺项尚未入队，可稍后重跑"}
                raise
            if run.get("dependency_stale"):
                return {"ok": False, "status": 409, "error": "原账号配置执行已更新，请读取当前任务后重跑"}
            task_gateway.notify_dispatch()
            queued = {"accepted": True, "task_id": existing["id"], "run_id": run["id"], "reused": False}
    else:
        queued = task_gateway.submit_durable_operation(
            task_type="account_setup_retry", account_id=int(account["id"]),
            email=str(account.get("email") or source.get("email") or ""),
            trigger="registration_job_retry", source_system="webui_runtime",
            source_id=source_id, idempotency_key=source_id,
            parent_task_id=int(parent["id"]) if parent else None,
            resource_family="openai_interactive", data=data,
            config_snapshot=captured, config_allowlist=tuple(captured),
        )
        if queued.get("busy") and not queued.get("accepted"):
            return {**queued, "ok": False, "status": 409,
                    "source_job_id": int(source["id"]), "retry_action": "twofa",
                    "error": "账号已有其它操作正在执行，本次密码缺项尚未入队，可稍后重跑"}
    accepted = bool(queued.get("accepted"))
    busy = bool(queued.get("busy"))
    if accepted and queued.get("task_id"):
        if parent and existing and not existing.get("parent_task_id"):
            operation_task_store.link_registration_setup_parent(
                task_id=int(queued["task_id"]), job_id=int(source["id"]), parent_task_id=int(parent["id"]),
            )
        db._patch_job(int(source["id"]), {"registration_account_task_id": int(queued["task_id"])})
    return {
        **queued, "ok": accepted or busy, "status": 200 if accepted or busy else 409,
        "created": accepted and not bool(queued.get("reused")),
        "reused": busy or bool(queued.get("reused")),
        "source_job_id": int(source["id"]), "retry_action": "twofa",
        "operation_task_id": queued.get("task_id"),
        "message": ("账号缺项已交给原生账号配置任务" if accepted
                    else "已有账号配置任务正在执行" if busy else queued.get("error") or "账号配置任务未入队"),
        "job": source,
        **({"debug_enabled": False, "debug_warning": "原生账号配置暂不支持完整网络抓包，已保留步骤日志"}
           if debug_enabled else {}),
    }


def _run_twofa_retry_job(
    job_id: int, log_file: str, email: str, account_id: int,
    account_task_id: int | None = None,
) -> None:
    """把升级前遗留的注册配置重跑迁交原生执行器，不伪造密码执行凭证。"""
    _activate_job(job_id)
    try:
        current = db.get_job(job_id)
        if not current or current.get("status") == "cancelled":
            account_task_store.finish_task(account_task_id, status="cancelled", message="注册配置重跑未启动")
            return
        if not _claim_job_for_worker(job_id):
            latest = db.get_job(job_id) or {}
            if latest.get("status") == "stopping":
                db.transition_job_status(job_id, ("stopping",), "stopped",
                                         completed_at=_now_iso(), error="用户手动停止")
            account_task_store.finish_task(account_task_id, status="cancelled", message="注册配置重跑未获执行资格")
            return
        _ensure_registration_run_context(db.get_job(job_id) or current)
        account = db.get_account(account_id)
        if not account:
            raise LookupError("原注册账号不存在，无法补齐配置")
        # 校验旧队列的冻结许可，不能先由当前配置补齐缺失国家。
        retry_snapshot = current.get("config_snapshot")
        if not isinstance(retry_snapshot, dict):
            retry_data = current.get("data")
            retry_snapshot = retry_data.get("config_snapshot") if isinstance(retry_data, dict) else None
        if isinstance(retry_snapshot, dict) and retry_snapshot.get("registration_driver") == "roxy":
            override = retry_snapshot.get("retry_proxy_country_override")
            if override is not None:
                from config.countries import ISO_3166_ALPHA2

                if (not isinstance(override, str) or override not in ISO_3166_ALPHA2
                        or override != _normalize_registration_country(retry_snapshot.get("proxy_country"))):
                    raise ValueError("重跑代理国家覆盖与本轮线路配置不一致")
        result = _submit_registration_account_setup(
            current, account, registration_options_for_job(current),
            debug_enabled=bool(current.get("debug_enabled")),
        )
        if not result.get("ok"):
            raise RuntimeError(result.get("error") or result.get("message") or "账号配置未入队")
        status = "success" if result.get("ready") else "partial_success"
        message = str(result.get("message") or "账号配置已交给原生任务执行")
        db.finish_job_progress(job_id, success=bool(result.get("ready")), detail=message)
        db.update_job(job_id, status=status, email=email, account_id=account_id,
                      error=None if result.get("ready") else message, completed_at=_now_iso(),
                      registration_account_task_id=result.get("operation_task_id"))
        account_task_store.finish_task(
            account_task_id, status=status, message=message,
            result_summary={"operation_task_id": result.get("operation_task_id"), "run_id": result.get("run_id")},
        )
    except Exception as exc:
        message = f"{type(exc).__name__}: {exc}"[:500]
        db.finish_job_progress(job_id, success=False, detail=message)
        db.update_job(job_id, status="failed", error=message, completed_at=_now_iso())
        account_task_store.finish_task(account_task_id, status="failed", message=message)
        logger.exception("[Job %s] 原注册配置任务迁交失败", job_id)
    finally:
        codex_retry_service.release(email)
        mark_execution_state("cleaning")
        final_job = db.get_job(job_id) or {}
        final_status = str(final_job.get("status") or "failed")
        if final_status not in {"success", "partial_success", "failed", "cancelled", "stopped"}:
            final_status = "failed"
        _finish_registration_run(final_status, error_message=final_job.get("error") or None,
                                 result_summary={"job_id": job_id, "action": "retry_twofa", "status": final_status})
        _deactivate_job(job_id)


# ============================================================
# 公共接口
# ============================================================

def submit_registration(
    count: int = 1,
    email_source: str | None = None,
    workers: int | None = None,
    *,
    debug_enabled: bool = False,
    registration_driver: str | None = None,
    proxy_wait_timeout: int | float | None = None,
) -> list[dict]:
    """
    创建 N 个持久排队任务，执行器只在共享许可允许时启动。
    email_source 会写入每个任务，任务执行时严格使用该来源，不跨平台兜底。

    Returns:
        N 个新创建的 job dict
    """
    if workers is not None:
        workers = validate_registration_workers(workers)
    selected_driver = (
        validate_registration_driver(registration_driver)
        if registration_driver is not None
        else None
    )
    if email_source is None:
        from config import email as _email_cfg
        from core.email.provider import parse_email_sources
        email_source = parse_email_sources(_email_cfg.EMAIL_SOURCE)[0]
    from core.email.provider import validate_email_source
    email_source = validate_email_source(email_source)

    # 批次快照与请求并发一起冻结；不把整批任务压入线程池等待。
    with _executor_lock:
        # 同一批任务共享入队瞬间的国家快照；即使配置在提交循环期间热加载，
        # 也不能让同一批排队任务分裂到不同的默认国家。
        registration_snapshot = registration_config_snapshot(proxy_wait_timeout=proxy_wait_timeout)
        if selected_driver is not None:
            _apply_registration_driver_snapshot(registration_snapshot, selected_driver)
        require_registration_deployment(registration_snapshot)
        effective_workers = configure_submission_workers(workers)
        batch_id = f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:8]}"
        from core.storage.registration import bulk_submission

        jobs = bulk_submission.create_jobs(
            count=count, email_source=email_source, batch_id=batch_id, workers=effective_workers,
            config_snapshot=registration_snapshot, debug_enabled=debug_enabled,
        )
        if jobs:
            start_dispatcher()
            notify_dispatch()
    logger.info(
        "[Service] 已提交 %s 个注册任务，源=%s，driver=%s，workers=%s，debug=%s",
        count,
        email_source,
        selected_driver or registration_snapshot.get("registration_driver"),
        effective_workers,
        bool(debug_enabled),
    )
    return jobs


def _account_for_job(job: dict) -> dict | None:
    email = str(job.get("email") or "").strip()
    if _attempt_id_for_job(job) is not None:
        from core.storage.registration.account_links import registration_account_link

        attempt, read_failed = _read_linked_attempt_for_job(job)
        root_id = _root_job_id_for_job(job)
        root = job if root_id == int(job.get("id") or 0) else db.get_job(root_id)
        link = registration_account_link(job, root, attempt) if not read_failed else None
        if link is None:
            return None
        email, linked_account_id = link
        if linked_account_id is not None:
            account = db.get_account(linked_account_id)
            return account if account and str(account.get("email") or "").strip().casefold() == email else None
        # 有 Attempt 的任务只采用显式账号归属；同邮箱的其他注册不能替它建关联。
        return None
    account_id = job.get("account_id")
    if account_id is not None:
        try:
            account = db.get_account(int(account_id))
            if account is not None and (
                not str(job.get("email") or "").strip()
                or str(account.get("email") or "").strip().casefold() == str(job["email"]).strip().casefold()
            ):
                return account
        except (TypeError, ValueError):
            pass
        return None
    batch_id = str(job.get("batch_id") or "").strip()
    if batch_id and email:
        try:
            # 同批次重复邮箱说明当前任务无法唯一对应到账号；不能因为另一个任务
            # 后来用同一地址建号，就把本任务误判成“已有账号，仅补跑 Codex”。
            if db.count_registration_jobs_by_batch_email(batch_id, email) > 1:
                logger.warning(
                    "[Service] 同批次邮箱关联不唯一，忽略按邮箱回查账号: batch_id=%s email=%s job_id=%s",
                    batch_id,
                    email,
                    job.get("id"),
                )
                return None
        except Exception:
            logger.exception(
                "[Service] 检查同批次邮箱唯一性失败，忽略按邮箱回查账号: batch_id=%s job_id=%s",
                batch_id,
                job.get("id"),
            )
            return None
    return db.get_account_by_email(email) if email else None


def _enrich_account_registration_state(account: dict | None) -> dict | None:
    """Attach normalized Attempt state for an actual resume decision.

    This is deliberately opt-in at execution boundaries. Retry-info list
    projections must stay query-bounded and therefore only use fields already
    present on the account row.
    """
    if not account or str(account.get("access_token") or "").strip():
        return account
    account_id = account.get("id")
    if account_id is None:
        return account
    try:
        from core.storage import registration as registration_store

        attempt = registration_store.get_latest_attempt_by_account(int(account_id))
    except Exception:
        return account
    return _with_registration_state(account, attempt)


def _with_registration_state(account: dict, attempt: dict | None) -> dict:
    if not attempt:
        return account
    enriched = dict(account)
    enriched["registration_target_status"] = attempt.get("target_status")
    enriched["registration_remote_account_state"] = attempt.get("remote_account_state")
    enriched["registration_checkpoint"] = enriched.get("registration_checkpoint") or attempt.get("checkpoint")
    return enriched


def _account_extra(account: dict | None) -> dict:
    if not account:
        return {}
    raw = account.get("extra_json") or {}
    if isinstance(raw, str):
        try:
            import json

            raw = json.loads(raw)
        except (TypeError, ValueError):
            raw = {}
    return dict(raw) if isinstance(raw, dict) else {}


def _pending_registration_password(account: dict | None) -> str:
    extra = _account_extra(account)
    checkpoint = str(extra.get("registration_checkpoint") or "").strip().lower()
    target_status = str(
        (account or {}).get("registration_target_status")
        or (account or {}).get("target_status")
        or ""
    ).strip().lower()
    if checkpoint != "email_verification_pending" and target_status != "email_verification_pending":
        return ""
    if str((account or {}).get("access_token") or "").strip():
        return ""
    return str(
        extra.get("account_password")
        or extra.get("registration_password")
        or extra.get("login_password")
        or ""
    ).strip()


def _restore_remail_registration_resume_context(
    *,
    email: str,
    registration_root_id: int,
    acquisition_id: str,
):
    """恢复 registration_resume 的原 Remail 上下文。

    优先读取注册根任务对应的持久领取意图；只有旧数据已经把 service token
    （或原订单号）保存到账号私有字段时，才允许在缺少意图的情况下恢复。这里
    不调用按邮箱搜索订单的兼容入口，避免重启后把同邮箱的其他订单误认成原订单。
    """
    address = str(email or "").strip()
    stable_id = str(acquisition_id or "").strip()
    if not address or not stable_id:
        raise RuntimeError("待邮箱验证账号缺少稳定 Remail 领取身份，无法继续验证")

    from core.storage.email import remail_orders

    intent = remail_orders.get_intent(stable_id, private=True)
    if intent:
        if (
            str(intent.get("owner_kind") or "") != "registration_root"
            or str(intent.get("owner_id") or "") != str(registration_root_id)
            or str(intent.get("acquisition_id") or "") != stable_id
        ):
            raise RuntimeError("原 Remail 领取意图与注册根任务不匹配，不能继续验证")
        from core.email.remail.order_coordinator import RemailOrderCoordinator

        coordinator = RemailOrderCoordinator()
        durable_account = coordinator._account_from_intent(intent)
        if not durable_account and str(intent.get("supplier_identity_ref") or "") != coordinator._supplier_ref():
            raise RuntimeError("原 Remail 订单供应商身份与当前配置不匹配，不能继续验证")
        from core.email.provider import restore_existing_remail_order
        account = restore_existing_remail_order(intent)
    else:
        # 旧账号没有 remail_order_intents 时，只接受账号私有保存的 token/order_no。
        # restore_account_context 默认禁止按邮箱搜索最新订单。
        from core.email.remail.client import restore_account_context

        account = restore_account_context(address)
        if account is None:
            raise RuntimeError("原 Remail 领取意图和账号私有取件凭据均不存在，不能按邮箱猜测订单")

    if str(account.email or "").strip().casefold() != address.casefold():
        raise RuntimeError("原 Remail 订单邮箱与待验证账号不匹配，不能继续")
    return account


def _account_login_password(account: dict | None) -> str:
    """读取账号当前密码；旧账号兼容历史字段。"""
    extra = _account_extra(account)
    return str(
        extra.get("account_password")
        or extra.get("login_password")
        or extra.get("registration_password")
        or ""
    ).strip()


def _account_twofa_ready(account: dict | None, twofa_failed: bool = False) -> bool:
    if twofa_failed or not account or not str(account.get("totp_secret") or "").strip():
        return False
    extra = _account_extra(account)
    return not bool(extra.get("totp_setup_pending"))


def _account_plan_ready(account: dict | None) -> bool:
    return bool(account and str(account.get("plan_check_status") or "").strip().lower() == "success")


_DEACTIVATED_ATTEMPT_RETRY_REASON = "注册 Attempt 已被上游明确确认永久失效，禁止重跑"
_ATTEMPT_READ_FAILED_RETRY_REASON = "注册 Attempt 读取失败，请稍后重试"
_RETRYABLE_REGISTRATION_JOB_STATUSES = (
    "success",
    "failed",
    "partial_success",
    "stopped",
    "cancelled",
    "interrupted",
    "request_unknown",
    "manual_reconcile",
)


def _attempt_is_deactivated(attempt: dict | None) -> bool:
    return str((attempt or {}).get("target_status") or "").strip().lower() == "deactivated"


def _attempt_id_for_job(job: dict) -> int | None:
    """仅为已建立事实链接的任务读取 Attempt；旧轻量任务不触发存储初始化。"""
    try:
        attempt_id = int(job.get("attempt_id"))
    except (TypeError, ValueError):
        return None
    return attempt_id if attempt_id > 0 else None


def _root_job_id_for_job(job: dict) -> int:
    try:
        root_job_id = int(job.get("root_job_id") or job.get("id") or 0)
    except (TypeError, ValueError):
        return 0
    return root_job_id if root_job_id > 0 else 0


def _registration_acquisition_id_for_root(root_job_id: int | str) -> str:
    """同一注册根任务在首次领取、子 Run 和人工重跑间共用的领取 ID。"""
    try:
        value = int(root_job_id)
    except (TypeError, ValueError):
        value = 0
    if value <= 0:
        raise ValueError("注册根任务缺少有效 ID，不能创建 Remail 领取意图")
    return f"registration:{value}"


def _read_linked_attempt_for_job(job: dict) -> tuple[dict | None, bool]:
    """读取任务关联的 Attempt，并明确区分未关联与读取失败。"""
    attempt_id = _attempt_id_for_job(job)
    if attempt_id is None:
        return None, False
    try:
        from core.storage import registration as registration_store

        attempt = registration_store.get_attempt(attempt_id)
        # 已建立 durable link 却找不到 Attempt，说明事实链不完整；不能把
        # “查不到”当成“没有永久失效”，否则会放行一条无法核验邮箱状态的重跑。
        return attempt, attempt is None
    except Exception:
        logger.exception("[Job %s] 读取根注册 Attempt 失败", job.get("id"))
        return None, True


def _registration_identity_email(source: dict, root: dict, attempt: dict | None) -> str:
    """从同一根链核验邮箱；空根记录只复用 Attempt 已领取的身份。"""
    if not attempt:
        return ""
    root_id = _root_job_id_for_job(source)
    attempt_id = _attempt_id_for_job(source)
    if (not root_id or str(root.get("id")) != str(root_id) or not attempt_id
            or _attempt_id_for_job(root) != attempt_id or str(attempt.get("id")) != str(attempt_id)):
        return ""
    links = [attempt[key] for key in ("root_job_id", "source_root_job_id") if attempt.get(key) is not None]
    if not links or any(str(value) != str(root_id) for value in links):
        return ""
    root_email = str(root.get("email") or "").strip().casefold()
    snapshot = str(attempt.get("email_snapshot") or "").strip().casefold()
    source_email = str(source.get("email") or "").strip().casefold()
    expected = root_email or snapshot
    if not expected or snapshot != expected:
        return ""
    if not root_email:
        selected = str(root.get("email_source") or "").strip()
        if (not selected or str(source.get("email_source") or "").strip() != selected
                or (attempt.get("email_source") and str(attempt["email_source"]).strip() != selected)):
            return ""
        # 根任务领邮箱前即失败时没有地址；子任务仍必须保存同一领取结果。
        if not source_email and str(source.get("id")) == str(root_id):
            source_email = expected
    legacy = str(attempt.get("email") or "").strip().casefold()
    return expected if source_email == expected and (not legacy or legacy == expected) else ""


def _registration_identity_facts_match(
    source: dict,
    root_job: dict,
    account: dict | None,
    attempt: dict | None,
    *,
    root_id: int,
) -> bool:
    """核验任务根链、原邮箱、账号和 Attempt 是否属于同一身份。"""
    if not account or not attempt:
        return False
    if not root_job:
        return False
    try:
        if int(root_job.get("id") or 0) != root_id:
            return False
        account_id = int(account.get("id"))
        attempt_id = int(attempt.get("id"))
        source_attempt_id = int(source.get("attempt_id"))
        root_attempt_id = int(root_job.get("attempt_id"))
    except (TypeError, ValueError):
        return False
    if account_id <= 0 or attempt_id <= 0 or source_attempt_id != attempt_id or root_attempt_id != attempt_id:
        return False
    for item in (source, root_job, attempt):
        linked_account_id = item.get("account_id")
        if linked_account_id is not None:
            try:
                if int(linked_account_id) != account_id:
                    return False
            except (TypeError, ValueError):
                return False
    for field in ("root_job_id", "source_root_job_id"):
        linked_root_id = attempt.get(field)
        if linked_root_id is not None:
            try:
                if int(linked_root_id) != root_id:
                    return False
            except (TypeError, ValueError):
                return False
    if attempt.get("root_job_id") is None and attempt.get("source_root_job_id") is None:
        return False
    expected_email = _registration_identity_email(source, root_job, attempt)
    if not expected_email:
        return False
    for address in (
        account.get("email"),
        attempt.get("email_snapshot"),
    ):
        if str(address or "").strip().casefold() != expected_email:
            return False
    legacy_attempt_email = str(attempt.get("email") or "").strip()
    if legacy_attempt_email and legacy_attempt_email.casefold() != expected_email:
        return False
    return True


def _roxy_resume_facts_match(
    source: dict, root_job: dict, account: dict | None, attempt: dict | None, *, root_id: int,
) -> bool:
    """恢复资料完整时继续同一身份，不以历史失败标记阻断续跑。"""
    if not _registration_identity_facts_match(source, root_job, account, attempt, root_id=root_id):
        return False
    extra = _account_extra(account)
    registration_checkpoint = str(
        extra.get("registration_checkpoint")
        or account.get("registration_checkpoint")
        or ""
    ).strip().lower()
    if registration_checkpoint != "email_verification_pending":
        return False
    if not _pending_registration_password(account):
        return False
    attempt_checkpoint = str(attempt.get("checkpoint") or "").strip().lower()
    if attempt_checkpoint in {
        "core_persisted", "completed",
    }:
        return False
    if attempt_checkpoint not in {
        "password_request_started", "password_confirmed", "otp_started", "otp_confirmed",
        "account_request_started", "account_confirmed", "token_obtained", "postprocessing",
        "manual_reconcile", "failed",
    }:
        return False
    attempt_target = str(attempt.get("target_status") or "").strip().lower()
    if attempt_target in {
        "completed", "deactivated",
    }:
        return False
    return True


def _pre_account_identity_facts_match(
    job: dict, root: dict | None, attempt: dict | None, *, allow_unclaimed_email: bool = False,
) -> bool:
    """无账号记录时，自动确认原任务链和 Attempt 使用同一邮箱。"""
    if not root or not attempt:
        return False
    root_id = _root_job_id_for_job(job)
    if str(root.get("id")) != str(root_id):
        return False
    if any(item.get("account_id") is not None for item in (job, root, attempt)):
        return False
    if not _attempt_id_for_job(job) or _attempt_id_for_job(job) != _attempt_id_for_job(root):
        return False
    if str(attempt.get("id")) != str(_attempt_id_for_job(job)):
        return False
    if str(attempt.get("root_job_id") or attempt.get("source_root_job_id")) != str(root_id):
        return False
    if any(attempt.get(key) is not None and str(attempt[key]) != str(root_id)
           for key in ("root_job_id", "source_root_job_id")):
        return False
    email = _registration_identity_email(job, root, attempt)
    if (not str(root.get("email") or "").strip() and not str(attempt.get("email_snapshot") or "").strip()
            and allow_unclaimed_email):
        # 邮箱尚未领取、注册尚未开始时没有原邮箱可复用；仍核对同一来源及 Attempt，
        # 让新 Run 继续领取。已有邮箱、密码或任何远端提交事实都不能进入此分支。
        source = str(root.get("email_source") or "").strip()
        return bool(
            source and str(job.get("email_source") or "").strip() == source
            and (not attempt.get("email_source") or str(attempt["email_source"]).strip() == source)
            and not any(str(value or "").strip() for value in (
                job.get("email"), attempt.get("email_snapshot"), attempt.get("email"),
            ))
            and attempt.get("checkpoint") == "created"
            and attempt.get("remote_identity_state") == "not_started"
            and attempt.get("remote_account_state") == "not_started"
            and attempt.get("local_account_state") in {"none", "not_started"}
            and (attempt.get("data") or {}).get("has_password") is not True
        )
    return bool(email)


def _pre_account_resume_facts_match(job: dict, root: dict | None, attempt: dict | None) -> bool:
    """原密码已保存时直接续跑；旧提交未知不要求人工核对。"""
    if not _pre_account_identity_facts_match(job, root, attempt):
        return False
    return (
        (attempt.get("data") or {}).get("has_password") is True
        and attempt.get("checkpoint") in {
            "password_request_started", "password_confirmed", "otp_started", "otp_confirmed",
            "account_request_started", "account_confirmed", "token_obtained", "postprocessing",
            "manual_reconcile", "failed",
        }
        and attempt.get("local_account_state") in {"none", "not_started"}
        and attempt.get("remote_account_state") != "confirmed"
        and attempt.get("target_status") not in {"completed", "deactivated"}
    )


def _private_registration_resume_password(job: dict) -> str:
    """执行时读取原 Attempt 私有密码，不创建待验证账号或替换凭据。"""
    from core.storage import registration

    root_id = _root_job_id_for_job(job)
    root = job if root_id == int(job.get("id") or 0) else db.get_job(root_id)
    attempt, read_failed = _read_linked_attempt_for_job(job)
    if read_failed or not _pre_account_resume_facts_match(job, root, attempt):
        raise RuntimeError("原任务邮箱或密码恢复资料不完整，无法继续原注册任务")
    private = registration.get_private_resume_context(int(attempt["id"]), email=str(job["email"]).strip())
    password = private.get("password")
    if not isinstance(password, str) or not password.strip():
        raise RuntimeError("原注册 Attempt 缺少已保存密码，无法继续原任务")
    return password


def _pre_account_retry_facts_match(job: dict, root: dict | None, attempt: dict | None) -> bool:
    """未落库任务按原邮箱和 Attempt 身份重跑，远端未知状态不关闭入口。"""
    if not _pre_account_identity_facts_match(job, root, attempt, allow_unclaimed_email=True):
        return False
    # 新 Run 复用原邮箱和 Attempt；旧回执、远端状态与历史检查点不作为重跑门槛。
    return (
        attempt.get("local_account_state") not in {"persisted", "saved"}
        and attempt.get("target_status") not in {"deactivated", "completed"}
    )


def _pre_account_submission_retry_reason(attempt: dict | None) -> str:
    """解释为什么账号尚未落库的注册任务不能重新派发。"""
    if not attempt or attempt.get("id") is None:
        return "缺少可核验的原邮箱或注册 Attempt，无法重跑原任务"
    return "缺少可核验的原邮箱或注册 Attempt，无法重跑原任务"


def _resume_driver_unsupported(job: dict) -> bool:
    """Rust 内核不接受已保存密码续跑；不能把入口指向必然失败的动作。"""
    snapshot = job.get("config_snapshot")
    if not isinstance(snapshot, dict):
        data = job.get("data")
        snapshot = data.get("config_snapshot") if isinstance(data, dict) else {}
    driver = str((snapshot or {}).get("registration_driver") or "").strip().lower()
    return driver == "sentinel_rs"


def _attempt_has_saved_password(attempt: dict | None) -> bool:
    """只读取原 Attempt 是否存有密码，不返回或记录密码本身。"""
    attempt = attempt or {}
    attempt_id = attempt.get("id")
    email = str(attempt.get("email") or attempt.get("email_snapshot") or "").strip()
    if not attempt_id or not email:
        return False
    try:
        from core.storage import registration

        context = registration.get_private_resume_context(int(attempt_id), email=email) or {}
    except Exception:
        return False
    return bool(str(context.get("password") or "").strip())


def _build_retry_info(
    job: dict,
    *,
    account: dict | None,
    successful_retry: dict | None,
    attempt: dict | None = None,
    attempt_read_failed: bool = False,
    root_job: dict | None = None,
) -> dict:
    """纯函数版本的任务重试投影；列表页可批量准备关联数据后复用。"""
    status = str(job.get("status") or "")
    info = {
        "retryable": False,
        "retry_action": None,
        "retry_label": None,
        "retry_reason": None,
        "display_status": status,
        "next_actions": [],
    }
    if status not in _RETRYABLE_REGISTRATION_JOB_STATUSES:
        return info

    if attempt_read_failed:
        info.update({
            "display_status": "failed",
            "retry_reason": _ATTEMPT_READ_FAILED_RETRY_REASON,
        })
        return info

    if _attempt_is_deactivated(attempt):
        info.update({
            "display_status": "failed",
            "retry_reason": _DEACTIVATED_ATTEMPT_RETRY_REASON,
        })
        return info

    attempt_target = str((attempt or {}).get("target_status") or "").strip().lower()
    root_id = _root_job_id_for_job(job)
    resume_root = job if root_id == int(job.get("id") or 0) else root_job
    error = str(job.get("error_message") or job.get("error") or "")
    if "remail_order_request_unknown" in error or ("Remail" in error and "订单结果待核验" in error):
        info["retry_reason"] = "邮箱订单结果待核验，不能重复下单；需先恢复原订单邮箱"
        return info
    if "registration_identity_verification_required" in error:
        info["display_status"] = "failed"
        info["retry_reason"] = "OpenAI 要求继续身份验证，自动重试无法通过；需人工处理或标记邮箱不可用"
        return info
    remote_account_exists = account is None and any(
        marker in error for marker in ("invalid_auth_step", "落地判定为已有账号")
    )
    if remote_account_exists:
        info["display_status"] = "failed"
        info["retry_reason"] = "远端已存在该邮箱账号且本地没有密码，不能重新执行注册；需人工处理或标记邮箱不可用"
        return info
    pre_account_retryable = account is None and _pre_account_retry_facts_match(
        job, resume_root, attempt,
    )
    private_resume = account is None and _pre_account_resume_facts_match(job, resume_root, attempt)
    if status in {"request_unknown", "manual_reconcile"} or attempt_target in {"request_unknown", "manual_reconcile"}:
        info["display_status"] = "failed"
        can_resume = private_resume or bool(
            account
            and resume_root
            and _roxy_resume_facts_match(job, resume_root, account, attempt, root_id=root_id)
        )
        can_retry = pre_account_retryable
        confirmed_core = bool(
            account and str(account.get("access_token") or "").strip()
            and attempt and attempt.get("remote_account_state") == "confirmed"
            and attempt.get("local_account_state") in {"persisted", "saved"}
            and _registration_identity_facts_match(job, resume_root, account, attempt, root_id=root_id)
        )
        if not can_resume and not can_retry and not confirmed_core:
            info["retry_reason"] = "缺少可核验的原邮箱或账号恢复资料，无法重跑原任务"
            return info
        if can_retry:
            info["retry_reason"] = "注册尚未进入账号创建阶段，复用原邮箱重跑"

    account_status = str((account or {}).get("account_status") or "").strip().lower()
    codex_status = str((account or {}).get("codex_status") or "").strip().lower()
    if account_status == "deactivated" or codex_status == "deactivated":
        info.update({
            "display_status": "failed",
            "retry_reason": "账号已被上游明确确认永久失效，禁止补跑注册后处理",
        })
        return info

    if successful_retry is not None:
        info["retry_reason"] = f"后续重试任务 #{successful_retry.get('id')} 已成功"
        info["successful_retry_job_id"] = successful_retry.get("id")
        return info

    if private_resume:
        info.update({
            "display_status": "failed",
            "retryable": True,
            "retry_action": "registration_resume",
            "retry_label": "继续注册",
            "retry_reason": "复用原邮箱和已保存密码，自动继续同一注册 Attempt",
            "next_actions": [{"action": "registration_resume", "retryable": True,
                              "reason": "使用原密码自动继续认证"}],
        })
        return info

    if account is None and not pre_account_retryable:
        info["display_status"] = "failed"
        info["retry_reason"] = _pre_account_submission_retry_reason(attempt)
        return info

    if status == "success" and account is None:
        return info
    if account and db.account_is_deactivated(account):
        info.update({
            "display_status": "deactivated",
            "retry_reason": "账号已废号，不能补跑 Codex",
            "next_actions": [],
        })
        return info
    pending_password = _pending_registration_password(account)
    pending_checkpoint = str(
        _account_extra(account).get("registration_checkpoint")
        or (account or {}).get("registration_checkpoint")
        or (account or {}).get("registration_target_status") or ""
    ).strip().lower()
    if (account and not str(account.get("access_token") or "").strip()
            and pending_checkpoint == "email_verification_pending" and not pending_password):
        info["retry_reason"] = "待验证账号缺少已保存密码，不能续跑"
        return info
    if account and pending_password:
        if not resume_root or not _roxy_resume_facts_match(
            job, resume_root, account, attempt, root_id=root_id,
        ):
            info["retry_reason"] = "待验证账号与原注册 Attempt 未核验，不能续跑"
            return info
        info.update({
            "display_status": "failed",
            "retryable": True,
            "retry_action": "registration_resume",
            "retry_label": "继续注册（协议内核）" if _resume_driver_unsupported(job) else "继续邮箱验证",
            "retry_reason": (
                "复用已保存密码，由协议内核继续邮箱验证（Rust 内核无续跑入口）"
                if _resume_driver_unsupported(job)
                else "注册尚未完成；复用原邮箱和已保存密码继续同一账号验证"
            ),
            "next_actions": [{
                "action": "registration_resume",
                "reason": "同一 Attempt 继续完成邮箱验证",
                "retryable": True,
            }],
        })
        return info

    steps = job.get("progress_steps") if isinstance(job.get("progress_steps"), dict) else {}
    codex_step = steps.get("codex") if isinstance(steps.get("codex"), dict) else {}
    codex_step_state = str(codex_step.get("state") or "").strip().lower()
    # 注册任务明确记录为 skipped 时，以任务运行事实为准。历史上曾在注册已
    # 跳过 Codex 后误创建补跑任务，随后把账号的兼容字段写成 failed；不能让
    # 这个旧字段再次把“跳过”展示成 Codex 失败。
    if codex_step_state == "skipped" and codex_status != "deactivated":
        codex_status = "skipped"
    twofa_step = steps.get("twofa") if isinstance(steps.get("twofa"), dict) else {}
    current_twofa_ready = _account_twofa_ready(account)
    # 旧注册 Job 的失败步骤只保留为历史证据；当前账号已有完整 2FA 事实时，
    # 不能再让旧失败标记把当前任务显示成 partial_success。
    twofa_failed = str(twofa_step.get("state") or "") == "failed" and not current_twofa_ready
    if not twofa_failed and account:
        extra = _account_extra(account)
        twofa = extra.get("twofa") if isinstance(extra, dict) else None
        twofa_failed = (
            isinstance(twofa, dict)
            and str(twofa.get("status") or "") == "failed"
            and not current_twofa_ready
        )

    registration_snapshot = job.get("config_snapshot") if isinstance(job.get("config_snapshot"), dict) else None
    password_required = bool(registration_snapshot.get("password_enabled", True)) if registration_snapshot else True
    plan_check_required = bool(registration_snapshot.get("plan_check_enabled", True)) if registration_snapshot else True
    twofa_required = (
        bool(registration_snapshot.get("twofa_enabled", True))
        if registration_snapshot
        else str(twofa_step.get("state") or "").strip().lower() != "skipped"
    )
    codex_required = bool(registration_snapshot.get("codex_enabled", True)) if registration_snapshot else codex_status != "skipped"
    from core.accounts.password_evidence import password_is_confirmed

    setup_missing = bool(account) and (
        (password_required and not password_is_confirmed(account))
        or (plan_check_required and not _account_plan_ready(account))
        or (twofa_required and not _account_twofa_ready(account, twofa_failed))
    )

    if account and job.get("account_id") is not None:
        codex_complete = (not codex_required) or codex_status in {"success", "skipped"}
        info["display_status"] = (
            "success"
            if codex_complete and not setup_missing
            else "partial_success"
        )

    # Expose the durable action vocabulary alongside the legacy single-action
    # projection.  A single account can legitimately need more than one
    # independent follow-up (for example Codex plus plan check).
    if account:
        twofa_state = "failed" if twofa_failed else "success" if _account_twofa_ready(account) else "pending"
        codex_state = codex_status or "failed"
        plan_state = "success" if _account_plan_ready(account) else "pending"
        summary = summarize_postprocess(
            core_success=True,
            password_present=password_is_confirmed(account),
            password_required=password_required,
            outcomes={
                "twofa": {"status": twofa_state, "ok": twofa_state == "success"},
                "codex": {"status": codex_state, "ok": codex_state in {"success", "skipped"}},
                "plan_check": {"status": plan_state, "ok": plan_state == "success"},
            },
            twofa_required=twofa_required,
            codex_enabled=codex_required,
            plan_check_required=plan_check_required,
        )
        info["next_actions"] = [action.as_dict() for action in summary.next_actions]

    if account:
        if codex_status == "deactivated":
            info["next_actions"] = []
            info["retry_reason"] = "账号已废号，不能补跑 Codex"
            return info
        if (
            setup_missing
            and codex_status in {"success", "skipped"}
            and password_is_confirmed(account)
            and _account_twofa_ready(account, twofa_failed)
            and not _account_plan_ready(account)
        ):
            info.update({
                "retryable": True,
                "retry_action": "plan_check",
                "retry_label": "重试套餐查询",
                "retry_reason": "账号核心、密码和 2FA 已就绪，仅套餐状态待确认",
            })
            return info
        if codex_status in {"success", "skipped"}:
            if setup_missing:
                config_only = not twofa_failed and (
                    not password_is_confirmed(account)
                    or not _account_plan_ready(account)
                )
                info.update({
                    "retryable": True,
                    "retry_action": "twofa",
                    "retry_label": "补齐账号配置" if config_only else "重试 2FA",
                    "retry_reason": (
                        "账号和 Codex 已完成，重新登录补齐账号密码、套餐和 Authenticator 2FA"
                        if codex_status == "success"
                        else "账号已创建，Codex 当前为跳过状态，重新登录补齐账号配置"
                    ),
                })
                return info
            info["retry_reason"] = (
                "账号和 Codex 授权均已完成"
                if codex_status == "success"
                else "账号已完成，Codex 自动授权已跳过"
            )
            return info
        if codex_status == "attention_required":
            info["next_actions"] = []
            info["retry_reason"] = "Codex 登录验证结果待核对，不能自动重新提交"
            return info
        info.update({
            "retryable": True,
            "retry_action": "codex",
            "retry_label": "补跑 Codex",
        })
        return info

    info.update({
        "retryable": True,
        "retry_action": "registration",
        "retry_label": "重试",
        "next_actions": [{
            "action": "registration_new",
            "reason": "未发现已持久化账号，可按 Attempt 恢复策略重新开始",
            "retryable": True,
        }],
    })
    return info


def get_retry_info(job: dict, *, account_override: dict | None = None) -> dict:
    """返回给 API/UI 的重试能力描述，不依赖前端猜测错误阶段。"""
    status = str(job.get("status") or "")
    if status not in _RETRYABLE_REGISTRATION_JOB_STATUSES:
        return _build_retry_info(job, account=None, successful_retry=None)
    successful_retry = db.get_successful_retry_for_job(int(job.get("id") or 0))
    account = None if successful_retry is not None else (
        account_override if account_override is not None else _account_for_job(job)
    )
    attempt, attempt_read_failed = _read_linked_attempt_for_job(job)
    roots = _retry_roots_for_jobs([job])
    return _build_retry_info(
        job,
        account=account,
        successful_retry=successful_retry,
        attempt=attempt,
        attempt_read_failed=attempt_read_failed,
        root_job=roots.get(_root_job_id_for_job(job)),
    )


_RETRY_ROOT_PROJECTION: ContextVar[bool] = ContextVar("_RETRY_ROOT_PROJECTION", default=False)


@contextmanager
def _retry_root_projection():
    """在只读列表重试投影期间对根任务启用窄列查询，不读取 data TOAST。"""
    token = _RETRY_ROOT_PROJECTION.set(True)
    try:
        yield
    finally:
        _RETRY_ROOT_PROJECTION.reset(token)


def _retry_jobs_by_ids(job_ids: list[int]) -> dict[int, dict]:
    """批量读取重试来源，避免任务中心每行单独查询。"""
    if not job_ids:
        return {}
    if _RETRY_ROOT_PROJECTION.get():
        from core.storage.registration import jobs_repository

        return jobs_repository.list_retry_root_jobs(job_ids)
    from core.storage import records as record_store

    rows = record_store.list_rows(record_store.JOBS, where='id = ANY(%s)', params=(job_ids,))
    return {int(row["id"]): row for row in rows}


def _retry_roots_for_jobs(jobs: list[dict]) -> dict[int, dict]:
    """子任务续跑必须核对根记录；缺失或读取失败时保持拒绝。"""
    ids = sorted({
        _root_job_id_for_job(job) for job in jobs
        if _root_job_id_for_job(job) != int(job.get("id") or 0)
    })
    try:
        with _retry_root_projection():
            return _retry_jobs_by_ids(ids)
    except Exception:
        logger.exception("读取续跑根任务失败，保持身份校验拒绝")
        return {}


def get_retry_info_bulk(jobs: list[dict]) -> dict[int, dict]:
    """批量生成列表重试信息，查询次数固定，不随当前页行数增长。"""
    rows = [dict(job) for job in (jobs or [])]
    terminal = [
        job for job in rows
        if str(job.get("status") or "") in _RETRYABLE_REGISTRATION_JOB_STATUSES
    ]
    successful_by_job = db.get_successful_retries_for_jobs(terminal)
    needs_accounts = [job for job in terminal if int(job.get("id") or 0) not in successful_by_job]
    roots = _retry_roots_for_jobs(terminal)
    root_ids = sorted({
        root_job_id
        for job in terminal
        if _attempt_id_for_job(job) is not None
        for root_job_id in [_root_job_id_for_job(job)]
        if root_job_id > 0
    })
    attempts_by_root = {}
    attempt_read_failed_roots: set[int] = set()
    if root_ids:
        try:
            from core.storage import registration as registration_store

            attempts_by_root = registration_store.get_attempts_for_root_jobs(root_ids)
        except Exception:
            logger.exception("批量读取根注册 Attempt 失败")
            # 任何已建立 Attempt link 的行都必须 fail closed；不能因一次
            # 批量读取异常而重新显示“重新执行注册”。
            attempt_read_failed_roots.update(root_ids)
        else:
            # 查询成功但缺少某个已链接根任务，同样属于事实链损坏。
            attempt_read_failed_roots.update(set(root_ids) - set(attempts_by_root))
    account_lookup_jobs = []
    for job in needs_accounts:
        lookup = job
        if not str(job.get("email") or "").strip():
            root_id = _root_job_id_for_job(job)
            attempt = attempts_by_root.get(root_id)
            root = roots.get(root_id) or job
            email = _registration_identity_email(job, root, attempt)
            if email:
                lookup = dict(job, email=email, account_id=job.get("account_id") or attempt.get("account_id"))
        account_lookup_jobs.append(lookup)
    from core.storage.registration.jobs_repository import retry_account_projection

    with retry_account_projection(roots_by_id=roots):
        accounts_by_job = db.get_accounts_for_jobs(account_lookup_jobs, attempts_by_root=attempts_by_root)
    return {
        int(job.get("id") or 0): _build_retry_info(
            job,
            account=accounts_by_job.get(int(job.get("id") or 0)),
            successful_retry=successful_by_job.get(int(job.get("id") or 0)),
            attempt=attempts_by_root.get(_root_job_id_for_job(job)),
            attempt_read_failed=_root_job_id_for_job(job) in attempt_read_failed_roots,
            root_job=roots.get(_root_job_id_for_job(job)),
        )
        for job in rows
    }


def attach_registration_resume_retry_info(tasks: list[dict]) -> None:
    """原注册与续跑按钮统一使用执行入口的校验，兼容旧待确认记录。"""
    task_actions = {
        "registration": "registration_retry", "registration_resume": "registration_resume",
        "codex": "codex_retry", "twofa": "twofa_retry", "plan_check": "plan_check",
    }
    selected: list[tuple[dict, int]] = []
    for task in tasks:
        if task.get("task_type") not in {"registration", "registration_resume"} or task.get("source_system") != "registration_chains":
            continue
        if task.get("target_status") not in {
            "not_created", "email_verification_pending", "request_unknown",
            "attention_required", "manual_reconcile", "account_available",
        }:
            continue
        task["retryable"] = False
        if task.get("status") in {"queued", "running", "stopping", "cancelling", "settling", "waiting"}:
            task["next_actions"] = []
            task["retry_reason"] = "任务仍在执行"
            continue
        source_id = next((
            action.get("source_job_id") for action in task.get("next_actions") or []
            if isinstance(action, dict) and action.get("action") in task_actions.values()
        ), None)
        if not source_id:
            runs = task.get("runs") or []
            latest = runs[-1] if runs else {}
            source_id = latest.get("source_id") if latest.get("source_system") == "registration_jobs" else None
        if not source_id:
            source_id = task.get("latest_legacy_job_id") or (task.get("data") or {}).get("latest_legacy_job_id")
        if not source_id:
            source_id = str(task.get("source_id") or "").split(":", 1)[0]
        task["next_actions"] = []
        task["retry_reason"] = "注册任务来源缺失，不能核验续跑身份"
        if str(source_id).isdigit():
            selected.append((task, int(source_id)))
    if not selected:
        return
    try:
        jobs = _retry_jobs_by_ids(sorted({ident for _, ident in selected}))
        infos = get_retry_info_bulk(list(jobs.values()))
    except Exception:
        logger.exception("任务中心读取注册重试能力失败，暂不展示续跑按钮")
        return
    for task, ident in selected:
        info = infos.get(ident) or {}
        task["retry_reason"] = info.get("retry_reason") or task["retry_reason"]
        if info.get("retryable") and info.get("retry_action") in task_actions:
            task["retryable"] = True
            task["retry_reason"] = info.get("retry_reason") or "可以重跑未完成步骤"
            action = task_actions[info["retry_action"]]
            task["next_actions"] = [{"action": action, "label": info.get("retry_label") or "重跑", "source_job_id": ident}]


def retry_job(
    job_id: int,
    workers: int | None = None,
    *,
    batch_id: str | None = None,
    batch_index: int | None = None,
    batch_size: int | None = None,
    registration_driver: str | None = None,
    debug_enabled: bool | None = None,
    proxy_country: str | None = None,
    _admissions: list["RetryAdmission"] | None = None,
    _facts: "_RetryFacts | None" = None,
    _followups: list["RetryFollowup"] | None = None,
) -> dict | None:
    """按原身份重跑终态任务，显式驱动或国家覆盖只冻结到新子任务。"""
    if workers is not None:
        try:
            workers = validate_registration_workers(workers)
        except ValueError as exc:
            return {"ok": False, "error": str(exc), "status": 400}
    if registration_driver is not None and registration_driver not in {"roxy", "protocol_oss_2"}:
        return {"ok": False, "error": "单任务驱动覆盖仅支持 roxy 或 protocol_oss_2", "status": 400}
    if debug_enabled is not None and type(debug_enabled) is not bool:
        return {"ok": False, "error": "debug_enabled 必须是布尔值", "status": 400}
    retry_country = None
    if proxy_country is not None:
        if not isinstance(proxy_country, str) or not _normalize_registration_country(proxy_country):
            return {"ok": False, "error": "proxy_country 必须是有效的两位国家码", "status": 400}
        retry_country = _normalize_registration_country(proxy_country)
    source = _facts.source if _facts is not None else db.get_job(job_id)
    if source is None:
        return {"ok": False, "error": "任务不存在", "status": 404}
    # 终态会先于 worker 的代理、调试记录器及浏览器资源收口写入数据库。
    # 等原 worker 完成退出后才能重跑，避免旧清理动作关闭新任务复用的现场。
    if is_job_worker_active(job_id):
        return {"ok": False, "error": "原任务仍在收口，暂不能重跑", "status": 409}

    if _facts is None:
        account = _enrich_account_registration_state(_account_for_job(source))
        retry_info = get_retry_info(source, account_override=account)
    else:
        account = _facts.account
        retry_info = _build_retry_info(
            source, account=account if _facts.successful is None else None,
            successful_retry=_facts.successful, attempt=_facts.source_attempt,
            attempt_read_failed=(_attempt_id_for_job(source) is not None and _facts.source_attempt is None),
            root_job=_facts.root,
        )
    if not retry_info["retryable"]:
        reason = retry_info.get("retry_reason") or f"当前状态不支持重试：{source.get('status')}"
        return {"ok": False, "error": reason, "status": 409}

    action = str(retry_info["retry_action"])
    if retry_country is not None:
        retry_driver = registration_driver or registration_options_for_job(source).get("registration_driver")
        if retry_driver != "roxy" or action not in {"registration", "registration_resume", "twofa"}:
            return {"ok": False, "error": "国家覆盖仅支持 Roxy 注册、续跑或账号配置重跑", "status": 409}
    retry_debug_enabled = bool(source.get("debug_enabled", False)) if debug_enabled is None else debug_enabled
    debug_notice = ({
        "debug_enabled": False,
        "debug_warning": "此类补跑暂不支持完整网络抓包，已正常入队并保留步骤日志",
    } if retry_debug_enabled and action in {"codex", "plan_check"} else {})
    root_id = int(source.get("root_job_id") or source.get("id") or job_id)
    root_record = _facts.root if _facts is not None else db.get_job(root_id)
    root_job = root_record or source
    attempt_job = root_job if _attempt_id_for_job(root_job) is not None else source
    if _facts is None:
        attempt, attempt_read_failed = _read_linked_attempt_for_job(attempt_job)
    else:
        attempt = _facts.root_attempt if attempt_job is root_job else _facts.source_attempt
        attempt_read_failed = _attempt_id_for_job(attempt_job) is not None and attempt is None
    if attempt_read_failed:
        return {"ok": False, "error": _ATTEMPT_READ_FAILED_RETRY_REASON, "status": 409}
    if _attempt_is_deactivated(attempt):
        return {"ok": False, "error": _DEACTIVATED_ATTEMPT_RETRY_REASON, "status": 409}
    if action == "registration_resume" and not (
        _roxy_resume_facts_match(source, root_job, account, attempt, root_id=root_id)
        or (account is None and _pre_account_resume_facts_match(source, root_job, attempt))
    ):
        return {
            "ok": False,
            "error": "续跑仅适用于原邮箱、保存密码及注册 Attempt 均可核验的待验证账号",
            "status": 409,
        }
    if registration_driver == "roxy":
        if action not in {"registration", "registration_resume", "twofa"}:
            return {
                "ok": False,
                "error": "Roxy 驱动覆盖仅适用于注册、继续邮箱验证或账号配置重跑",
                "status": 409,
            }
    if batch_id is None:
        batch_id = str(root_job.get("batch_id") or source.get("batch_id") or "") or None
        batch_index = int(root_job.get("batch_index") or source.get("batch_index") or 1)
        batch_size = int(root_job.get("batch_size") or source.get("batch_size") or 1)
        # 同一批次的重跑沿用原额度，不能借入口 workers 覆盖历史批次限制。
        workers = max(1, int(root_job.get("batch_workers") or source.get("batch_workers") or 1))
    elif workers is None:
        workers = max(1, int(root_job.get("batch_workers") or source.get("batch_workers") or 1))
    source_email = str(source.get("email") or "").strip()
    root_email = str(root_job.get("email") or "").strip()
    email = str((account or {}).get("email") or source_email or "").strip()
    account_id = int(account["id"]) if account and account.get("id") is not None else None
    if action == "registration":
        # 普通注册重跑属于同一根任务链；根任务保存的地址才是不可替换的原邮箱。
        # 仅为兼容根记录尚未回填邮箱的历史链，才退回当前失败任务自身的快照。
        email = root_email or source_email or _registration_identity_email(source, root_job, attempt)
    elif action == "registration_resume" and not email:
        email = _registration_identity_email(source, root_job, attempt)
    if action == "registration":
        if root_record is None and root_id != int(source.get("id") or 0):
            return {
                "ok": False,
                "error": "原注册根任务不存在，无法确认原邮箱来源",
                "status": 409,
            }
        try:
            from core.email.provider import validate_email_source

            retry_email_source = validate_email_source(str(root_job.get("email_source") or ""))
        except ValueError:
            return {
                "ok": False,
                "error": "原邮箱来源缺失或不明确，不能切换来源或邮箱重跑",
                "status": 409,
            }
    else:
        retry_email_source = str(source.get("email_source") or root_job.get("email_source") or "outlook")
    if action == "plan_check":
        if not email or account_id is None:
            return {"ok": False, "error": "已保存账号信息不完整，无法查询套餐", "status": 409}
        if _followups is not None:
            from core.accounts.plans import service as plan_service
            from core.operations import task_gateway
            from core.storage.registration.retry_followups import RetryFollowup

            if not str((account or {}).get("access_token") or "").strip():
                return {"ok": False, "error": "账号缺少 access_token", "status": 409}
            snapshot = task_gateway.normalize_config_snapshot(
                plan_service.get_config_snapshot(), allowlist=plan_service.PLAN_CONFIG_ALLOWLIST,
            )
            _followups.append(RetryFollowup(
                source=source, account=account, action=action, config_snapshot=snapshot,
                config_allowlist=tuple(snapshot), trigger="registration_retry_plan_check",
                data={"timezone_offset_min": "-", "proxy_source": plan_service._captured_proxy_source("plan-check")},
                root=root_job, attempt=attempt,
            ))
            return None
        try:
            from core.accounts.plans.service import enqueue_account_plan_check

            queued = enqueue_account_plan_check(
                account_id=account_id,
                email=email,
                access_token=str((account or {}).get("access_token") or ""),
                trigger="registration_retry_plan_check",
                source_job_id=int(job_id),
            )
        except Exception as exc:
            return {"ok": False, "error": f"套餐查询入队异常：{type(exc).__name__}: {exc}", "status": 503}
        if not queued.get("accepted") and not queued.get("busy"):
            return {"ok": False, "error": queued.get("error") or "套餐查询入队失败", "status": 409}
        return {
            "ok": True,
            "created": bool(queued.get("accepted")),
            "reused": bool(queued.get("busy")),
            "retry_action": action,
            "source_job_id": int(job_id),
            "operation_task_id": queued.get("task_id"),
            "run_id": queued.get("run_id"),
            "message": "套餐查询已入队" if queued.get("accepted") else "已有套餐查询正在执行",
            **debug_notice,
        }
    if action == "codex":
        # 注册任务只提供父上下文；Codex 补跑本身由原生 operation run 执行，
        # 不再额外创建 registration_job + account_action_task 两份重复记录。
        from core.codex import operation_service as codex_operation_service
        from core import operation_task_store

        if _followups is not None:
            from core.storage.registration.retry_followups import RetryFollowup

            snapshot = codex_operation_service._config_snapshot()
            unavailable = codex_operation_service._deployment_unavailable(snapshot)
            if unavailable:
                return {"ok": False, "status": 503 if unavailable.get("unavailable") else 409, **unavailable}
            enabled, reason = codex_operation_service._feature_ready(snapshot)
            if not enabled:
                return {"ok": False, "status": 503, "feature": "codex_retry", "error": reason, "unavailable": True}
            _followups.append(RetryFollowup(
                source=source, account=account, action=action, config_snapshot=snapshot,
                config_allowlist=tuple(snapshot), data={}, trigger="registration_job_retry",
                root=root_job, attempt=attempt,
            ))
            return None
        parent = operation_task_store.find_task_by_source(
            "registration_jobs", str(job_id), include_runs=True,
        )
        queued = codex_operation_service.submit(
            email,
            trigger="registration_job_retry",
            parent_task_id=int(parent["id"]) if parent else None,
            source_job_id=int(job_id),
        )
        if not queued.get("accepted"):
            return {
                "ok": False,
                "error": queued.get("error") or "Codex 补跑入队失败",
                "status": 503 if queued.get("unavailable") else 409,
                **queued,
            }
        return {
            "ok": True,
            "created": True,
            "reused": False,
            "message": f"已创建 Codex 子任务 #{queued['task_id']}，attempt #{queued['run_id']}",
            "source_job_id": int(job_id),
            "retry_action": action,
            "operation_task_id": queued["task_id"],
            "run_id": queued["run_id"],
            "job": source,
            **debug_notice,
        }
    retry_snapshot = registration_options_for_job(source)
    # 国家可沿任务链冻结；强制换线许可只属于本次明确请求，不能跨重跑继承。
    retry_snapshot.pop("retry_proxy_country_override", None)
    if registration_driver == "roxy":
        retry_snapshot["registration_driver"] = "roxy"
        if action == "twofa":
            retry_snapshot["twofa_driver"] = "browser"
    elif registration_driver == "protocol_oss_2":
        if action != "registration_resume":
            return {"ok": False, "error": "protocol_oss_2 覆盖仅支持继续注册", "status": 409}
        retry_snapshot["registration_driver"] = "protocol_oss_2"
    elif action == "registration_resume" and retry_snapshot.get("registration_driver") == "sentinel_rs":
        # Rust 内核没有续跑入口：复用已保存密码，交给支持原身份续跑的协议内核。
        retry_snapshot["registration_driver"] = "protocol_oss_2"
        logger.info("[Job %s] 续跑驱动自动切换：sentinel_rs -> protocol_oss_2", job_id)
    if (
        action == "registration"
        and retry_snapshot.get("registration_driver") == "sentinel_rs"
        and _attempt_has_saved_password(attempt)
    ):
        # Rust 内核没有续跑入口：带已保存密码的重跑必须在准入前就切到协议内核，
        # 否则并发许可类型与所选驱动不一致，会秒失败。
        retry_snapshot["registration_driver"] = "protocol_oss_2"
        logger.info("[Job %s] 带已保存密码重跑，驱动自动切换：sentinel_rs -> protocol_oss_2", job_id)
    if retry_country is not None:
        retry_snapshot["proxy_country"] = retry_country
        retry_snapshot["retry_proxy_country_override"] = retry_country
    if action == "twofa":
        if not email or account_id is None:
            return {"ok": False, "error": "已保存账号信息不完整，无法执行账号补跑", "status": 409}
        return _submit_registration_account_setup(
            source, account, retry_snapshot, debug_enabled=retry_debug_enabled,
            _followups=_followups, _root=root_job, _attempt=attempt,
        )
    unavailable = registration_deployment_unavailable(retry_snapshot)
    if unavailable:
        return {"ok": False, "status": 503, **unavailable}

    if _admissions is not None and action in {"registration", "registration_resume"}:
        from core.storage.registration.bulk_retry import RetryAdmission

        _admissions.append(RetryAdmission(
            source=source, root=root_job, attempt=attempt, action=action,
            email=email or None, email_source=retry_email_source,
            account=account if action == "registration_resume" else None,
            batch_id=batch_id, batch_index=batch_index, batch_size=batch_size,
            workers=workers, config_snapshot=retry_snapshot,
            debug_enabled=retry_debug_enabled,
        ))
        return None

    try:
        job_type = "registration_resume" if action == "registration_resume" else "registration"
        job, created = db.create_retry_job(
            int(job_id),
            job_type=job_type,
            email_source=retry_email_source,
            email=(email or None) if action in {"registration_resume", "registration"} else None,
            account_id=account_id if action == "registration_resume" else None,
            batch_id=batch_id,
            batch_index=batch_index,
            batch_size=batch_size,
            batch_workers=workers,
            data={"config_snapshot": retry_snapshot, "registration_dispatch_ready": False},
        )
    except LookupError as exc:
        return {"ok": False, "error": str(exc), "status": 404}
    except ValueError as exc:
        return {"ok": False, "error": str(exc), "status": 409}

    if not created:
        return _reused_retry_result(
            job_id, action, job, debug_enabled=debug_enabled,
            retry_country=retry_country, registration_driver=registration_driver,
        )

    try:
        if retry_debug_enabled and action in {"registration", "registration_resume"}:
            from core.registration.debug import patch_job
            if not patch_job(
                int(job["id"]),
                debug_enabled=True,
                debug_state="pending",
                debug_policy=dict(source.get("debug_policy") or {
                    "capture_network": True,
                    "hold_on_failure": True,
                    "preserve_success_browser": False,
                }),
            ):
                raise RuntimeError("重试任务调试设置保存失败")
            debug_job = db.get_job(int(job["id"]))
            if not debug_job or debug_job.get("debug_enabled") is not True:
                raise RuntimeError("重试任务调试设置未确认保存成功")
            job = debug_job

        configure_submission_workers(workers)
        _enqueue_job(int(job["id"]), account_task_id=None)
    except Exception as exc:
        db.update_job(
            int(job["id"]),
            status="failed",
            error=f"队列提交失败：{type(exc).__name__}: {exc}"[:500],
            completed_at=_now_iso(),
        )
        logger.exception("[Service] 重试任务 #%s 提交线程池失败", job["id"])
        return {"ok": False, "error": "重试任务创建成功，但提交执行失败", "status": 500, "job": db.get_job(int(job["id"]))}

    return _created_retry_result(job_id, action, job)


def _created_retry_result(job_id: int, action: str, job: dict) -> dict:
    return {
        "ok": True,
        "created": True,
        "reused": False,
        "message": f"已创建重试任务 #{job['id']}（{ {'codex': 'Codex 补跑', 'twofa': '账号配置补跑', 'registration_resume': '继续邮箱验证'}.get(action, '完整注册') }）",
        "source_job_id": int(job_id),
        "retry_action": action,
        "job": job,
    }


def _reused_retry_result(
    job_id: int, action: str, job: dict, *, debug_enabled: bool | None,
    retry_country: str | None = None, registration_driver: str | None = None,
) -> dict:
    if debug_enabled is not None and bool(job.get("debug_enabled", False)) != debug_enabled:
        return {"ok": False, "error": "同一 Attempt 已有不同调试设置的运行，不能中途切换抓包", "status": 409}
    if retry_country is not None:
        active_snapshot = job.get("config_snapshot")
        if not isinstance(active_snapshot, dict):
            active_data = job.get("data")
            active_snapshot = active_data.get("config_snapshot") if isinstance(active_data, dict) else None
        observed_country = _normalize_registration_country(job.get("proxy_region"))
        if (not isinstance(active_snapshot, dict)
                or active_snapshot.get("registration_driver") != "roxy"
                or _snapshot_registration_country(active_snapshot) != retry_country
                or active_snapshot.get("retry_proxy_country_override") != retry_country
                or (observed_country and observed_country != retry_country)):
            return {"ok": False, "error": "同一 Attempt 已有其他国家配置的任务，不能中途切换线路", "status": 409}
    if registration_driver == "roxy":
        active_snapshot = job.get("config_snapshot")
        if not isinstance(active_snapshot, dict):
            active_data = job.get("data")
            active_snapshot = active_data.get("config_snapshot") if isinstance(active_data, dict) else None
        if not isinstance(active_snapshot, dict) or active_snapshot.get("registration_driver") != "roxy":
            return {
                "ok": False,
                "error": "同一 Attempt 已有其他驱动的任务在排队或运行",
                "status": 409,
            }
        if action == "twofa" and active_snapshot.get("twofa_driver") != "browser":
            return {
                "ok": False,
                "error": "同一 Attempt 已有其他 2FA 驱动的任务在排队或运行",
                "status": 409,
            }
    return {
        "ok": True,
        "created": False,
        "reused": True,
        "message": f"已有重试任务 #{job['id']} 在排队或运行中",
        "source_job_id": int(job_id),
        "retry_action": action,
        "job": job,
    }


@dataclass(frozen=True)
class _RetryFacts:
    source: dict | None
    root: dict | None = None
    source_attempt: dict | None = None
    root_attempt: dict | None = None
    account: dict | None = None
    successful: dict | None = None


def _prefetch_retry_facts(job_ids: list[int]) -> dict[int, _RetryFacts]:
    from core.storage import registration

    jobs = _retry_jobs_by_ids(job_ids)
    terminal = [job for job in jobs.values() if job["status"] in _RETRYABLE_REGISTRATION_JOB_STATUSES]
    roots = dict(jobs)
    missing_root_ids = sorted({_root_job_id_for_job(job) for job in terminal} - jobs.keys())
    roots.update(_retry_jobs_by_ids(missing_root_ids))
    attempt_ids = sorted({
        attempt_id for job in (*terminal, *roots.values())
        if (attempt_id := _attempt_id_for_job(job)) is not None
    })
    try:
        attempts = registration.get_attempts_by_ids(attempt_ids)
    except Exception:
        logger.exception("批量读取重跑关联 Attempt 失败")
        attempts = {}
    accounts = db.get_accounts_for_jobs(
        terminal,
        attempts_by_root={
            root_id: attempts[attempt_id] for root_id, root in roots.items()
            if (attempt_id := _attempt_id_for_job(root)) in attempts
        },
    )
    account_ids = sorted({
        int(row["id"]) for row in accounts.values() if not str(row.get("access_token") or "").strip()
    })
    try:
        account_attempts = registration.get_latest_attempts_by_accounts(account_ids)
    except Exception:
        account_attempts = {}
    successful = db.get_successful_retries_for_jobs(terminal)
    facts = dict.fromkeys(job_ids, _RetryFacts(source=None))
    for job_id, job in jobs.items():
        root = roots.get(_root_job_id_for_job(job))
        account = accounts.get(job_id)
        facts[job_id] = _RetryFacts(
            source=job, root=root, source_attempt=attempts.get(_attempt_id_for_job(job)),
            root_attempt=attempts.get(_attempt_id_for_job(root or job)),
            account=_with_registration_state(account, account_attempts.get(account["id"])) if account else None,
            successful=successful.get(job_id),
        )
    return facts


def retry_jobs(job_ids: list[int], *, workers: int, debug_enabled: bool | None = None) -> dict[int, dict]:
    """Validate each source through the regular retry policy, then admit registration runs together."""
    from core.storage.registration.bulk_retry import RetryAdmission, admit

    plans: list[RetryAdmission] = []
    followups: list["RetryFollowup"] = []
    results = {}
    options = {} if debug_enabled is None else {"debug_enabled": debug_enabled}
    facts = _prefetch_retry_facts(job_ids)
    for job_id in job_ids:
        snapshot = facts[job_id]
        result = retry_job(
            job_id, workers=workers, _admissions=plans, _facts=snapshot, _followups=followups, **options,
        )
        if result is not None:
            results[job_id] = result
    pending = []
    for plan in plans:
        if is_job_worker_active(plan.source_id):
            results[plan.source_id] = {"ok": False, "error": "原任务仍在收口，暂不能重跑", "status": 409}
        else:
            pending.append(plan)
    admissions = admit(pending)
    started = []
    for plan in reversed(pending):
        outcome = admissions[plan.source_id]
        if isinstance(outcome, dict):
            results[plan.source_id] = outcome
        else:
            job, created = outcome
            if created:
                started.append(plan)
                results[plan.source_id] = _created_retry_result(plan.source_id, plan.action, job)
            else:
                results[plan.source_id] = _reused_retry_result(
                    plan.source_id, plan.action, job, debug_enabled=debug_enabled,
                )
    if started:
        # 与逐条入口一样，默认并发沿用最后一个创建成功的原批次设置。
        configure_submission_workers(started[0].workers)
    if started:
        start_dispatcher()
        notify_dispatch()
    if followups:
        from core.operations import task_gateway
        from core.storage.registration.retry_followups import admit as admit_followups

        try:
            outcomes = admit_followups(followups)
        except Exception:
            logger.exception("批量注册后处理入队失败")
            outcomes = {int(plan.source["id"]): {
                "accepted": False, "busy": False, "status": 503, "error": "账号补跑入队失败，请刷新后重试",
            } for plan in followups}
        for plan in followups:
            outcome = outcomes[int(plan.source["id"])]
            if plan.action == "codex" and outcome.get("accepted") and not outcome.get("reused"):
                task_run_log.append(
                    outcome.get("log_file"), level="INFO", message="Codex operation 已进入数据库队列",
                    task_id=outcome.get("task_id"), run_id=outcome.get("run_id"), stage="queued",
                    event_type="note.info",
                )
            results[int(plan.source["id"])] = _followup_retry_result(
                plan, outcome, debug_enabled=debug_enabled,
            )
        if any(result.get("accepted") and not result.get("reused") for result in outcomes.values()):
            task_gateway.notify_dispatch()
    return results


def _followup_retry_result(plan: "RetryFollowup", queued: dict, *, debug_enabled: bool | None = None) -> dict:
    source_id = int(plan.source["id"])
    action = plan.action
    if debug_enabled is None:
        debug_enabled = bool(plan.source.get("debug_enabled")) if action != "twofa" else bool(plan.data.get("debug_enabled"))
    debug_notice = ({
        "debug_enabled": False,
        "debug_warning": ("原生账号配置暂不支持完整网络抓包，已保留步骤日志" if action == "twofa"
                          else "此类补跑暂不支持完整网络抓包，已正常入队并保留步骤日志"),
    } if debug_enabled else {})
    accepted, busy = bool(queued.get("accepted")), bool(queued.get("busy"))
    if action == "plan_check":
        if not accepted and not busy:
            return {"ok": False, "error": queued.get("error") or "套餐查询入队失败",
                    "status": queued.get("status", 409)}
        return {"ok": True, "created": accepted, "reused": busy, "retry_action": action,
                "source_job_id": source_id, "operation_task_id": queued.get("task_id"),
                "run_id": queued.get("run_id"), "message": "套餐查询已入队" if accepted else "已有套餐查询正在执行",
                **debug_notice}
    if action == "codex":
        if not accepted:
            return {"ok": False, "error": queued.get("error") or "Codex 补跑入队失败",
                    **queued, **debug_notice}
        return {"ok": True, "created": True, "reused": False, "retry_action": action,
                "source_job_id": source_id, "operation_task_id": queued["task_id"], "run_id": queued["run_id"],
                "job": plan.source,
                "message": f"已创建 Codex 子任务 #{queued['task_id']}，attempt #{queued['run_id']}", **debug_notice}
    if busy and not accepted:
        return {**queued, "ok": False, "status": queued.get("status", 409),
                "source_job_id": source_id, "retry_action": action,
                "error": "账号已有其它操作正在执行，本次密码缺项尚未入队，可稍后重跑", **debug_notice}
    return {
        **queued, "ok": accepted or busy, "status": 200 if accepted or busy else queued.get("status", 409),
        "created": accepted and not bool(queued.get("reused")), "reused": busy or bool(queued.get("reused")),
        "source_job_id": source_id, "retry_action": action, "operation_task_id": queued.get("task_id"),
        "message": ("账号缺项已交给原生账号配置任务" if accepted else "已有账号配置任务正在执行" if busy
                    else queued.get("error") or "账号配置任务未入队"),
        "job": plan.source, **debug_notice,
    }


def cancel_pending_jobs(*, batch_id: str | None = None) -> int:
    """
    把 status=pending 的任务批量改成 cancelled，避免它们被执行。
    如果传入 batch_id，只处理指定批次。
    已经在 running 的任务不动（线程池中无法中途打断）。
    返回成功取消的数量。
    """
    cancelled = db.cancel_pending_jobs(batch_id=batch_id)
    scope = f"批次 {batch_id}" if batch_id else "全部"
    logger.info("[Service] 已取消 %s 个排队任务（范围=%s）", cancelled, scope)
    return cancelled


def request_stop_job(job_id: int) -> dict:
    """手动停止单个注册任务。pending 直接取消；running 设置停止标记，运行线程会在检查点退出。"""
    job = db.get_job(job_id)
    if not job:
        return {"ok": False, "error": "任务不存在", "status": 404}
    status = job.get("status")
    now_iso = _now_iso()
    if status == "pending":
        changed = db.transition_job_status(
            job_id,
            ("pending",),
            "cancelled",
            completed_at=now_iso,
            error_message="用户手动停止/取消排队",
        )
        if not changed:
            latest = db.get_job(job_id) or {}
            return request_stop_job(job_id) if latest.get("status") != status else {
                "ok": False,
                "error": "任务状态刚刚发生变化，请刷新后重试",
                "status": 409,
            }
        _append_job_log(job_id, "用户手动停止：任务尚未运行，已取消排队。")
        return {"ok": True, "message": "排队任务已取消", "job_id": job_id, "state": "cancelled"}
    if status in ("success", "partial_success", "failed", "cancelled", "stopped", "interrupted"):
        return {"ok": True, "message": f"任务已结束：{status}", "job_id": job_id, "state": status}
    if status in ("running", "stopping"):
        with _STOP_LOCK:
            active = int(job_id) in _ACTIVE_JOBS
            ev = _STOP_EVENTS.get(int(job_id)) if active else None
            if ev is not None:
                ev.set()
        if not active or ev is None:
            # Web 服务重启、线程异常退出、历史残留 stopping，或之前手动停止时只创建了 stop event
            # 但没有真实线程实例：直接落为 stopped，避免永远卡在“停止中”。
            with _STOP_LOCK:
                _STOP_EVENTS.pop(int(job_id), None)
                _ACTIVE_JOBS.discard(int(job_id))
            changed = db.transition_job_status(
                job_id,
                ("running", "stopping"),
                to_status="stopped",
                completed_at=now_iso,
                error_message="用户手动停止（任务实例不存在）",
            )
            if not changed:
                latest = db.get_job(job_id) or {}
                return {
                    "ok": True,
                    "message": f"任务已结束：{latest.get('status') or 'unknown'}",
                    "job_id": job_id,
                    "state": latest.get("status") or "unknown",
                }
            _retain_job_email(
                str(job.get("email") or "").strip() or None,
                "任务实例不存在，注册结果无法确认",
                source=str(job.get("email_source") or "") or None,
            )
            _append_job_log(job_id, "用户手动停止：未找到运行中的任务实例，已直接标记为已停止。")
            logger.warning("[Service] 用户停止任务 #%s：任务实例不存在，已直接标记 stopped", job_id)
            return {"ok": True, "message": "任务实例不存在，已直接标记为已停止", "job_id": job_id, "state": "stopped"}
        changed = db.transition_job_status(
            job_id,
            ("running",),
            "stopping",
            error_message="用户手动停止中",
        )
        if not changed:
            latest = db.get_job(job_id) or {}
            if latest.get("status") in ("stopping", "stopped"):
                return {
                    "ok": True,
                    "message": f"任务已{('停止中' if latest.get('status') == 'stopping' else '停止')}",
                    "job_id": job_id,
                    "state": latest.get("status"),
                }
            return {
                "ok": False,
                "error": f"任务状态刚刚变为：{latest.get('status') or '未知'}",
                "status": 409,
            }
        _append_job_log(job_id, "用户手动停止：已发送停止信号，任务会在当前步骤检查点退出。")
        logger.warning("[Service] 用户请求停止任务 #%s", job_id)
        return {"ok": True, "message": "已发送停止信号", "job_id": job_id, "state": "stopping"}
    return {"ok": False, "error": f"当前状态不支持停止：{status}", "status": 409}


def request_stop_batch(batch_id: str, *, cancel_pending: bool = False) -> dict:
    """在服务端一次处理整个注册批次，避免前端并发发出 N 个控制请求。"""
    batch_key = str(batch_id or "").strip()
    if not batch_key:
        return {"ok": False, "error": "批次 ID 为空", "status": 400}

    from core.storage import records

    jobs = records.list_rows(records.JOBS, where="batch_id = %s", params=(batch_key,))
    if not jobs:
        return {"ok": False, "error": "批次不存在", "status": 404}

    cancelled = cancel_pending_jobs(batch_id=batch_key) if cancel_pending else 0
    from core.storage.registration.batch_stop import request_stops, retained_sources

    selected = [int(row["id"]) for row in jobs if row.get("status") in ("running", "stopping")]
    with _STOP_LOCK:
        active = {ident for ident in selected if ident in _ACTIVE_JOBS and _STOP_EVENTS.get(ident) is not None}
        for ident in active:
            _STOP_EVENTS[ident].set()
        for ident in set(selected) - active:
            _STOP_EVENTS.pop(ident, None)
            _ACTIVE_JOBS.discard(ident)
    outcomes = request_stops(selected, active_job_ids=active, now_iso=_now_iso())
    missing_sources = retained_sources([
        row.get("email") for row in outcomes.values()
        if row.get("_stop_changed") and row.get("status") == "stopped" and not row.get("email_source")
    ])
    stopping = 0
    stopped = 0
    completed = 0
    for ident in selected:
        row = outcomes.get(ident) or {}
        state = row.get("status")
        if state == "stopping":
            stopping += 1
        elif state == "stopped":
            stopped += 1
        elif state in ("success", "failed", "cancelled", "partial_success"):
            completed += 1
        if not row.get("_stop_changed"):
            continue
        if state == "stopped":
            _retain_job_email(str(row.get("email") or "").strip() or None, "任务实例不存在，注册结果无法确认",
                              source=str(row.get("email_source") or missing_sources.get(
                                  str(row.get("email") or "").strip().lower()) or "") or None)
        message = ("用户手动停止：未找到运行中的任务实例，已直接标记为已停止。" if state == "stopped"
                   else "用户手动停止：已发送停止信号，任务会在当前步骤检查点退出。")
        task_run_log.append(row.get("log_file"), level="WARNING", message=message, task_id=ident,
                            stage="cancelling", event_type="run.cancel_requested")

    return {
        "ok": True,
        "batch_id": batch_key,
        "cancelled": cancelled,
        "stopping": stopping,
        "stopped": stopped,
        "completed": completed,
        "message": (
            f"已请求停止 {stopping} 个运行中任务"
            + (f"，取消 {cancelled} 个排队任务" if cancel_pending else "")
        ),
    }


def read_job_log(job_id: int, max_bytes: int = 50_000) -> str:
    """读取任务日志文件最后 max_bytes 字节，给 Web UI 显示。"""
    job = db.get_job(job_id)
    if not job or not job.get("log_file"):
        return ""
    p = task_run_log.resolve_path(job["log_file"])
    if not p.exists():
        return ""
    payload = task_run_log.read_incremental(job.get("log_file"), limit=1000, max_bytes=max_bytes)
    if payload.get("available"):
        lines = []
        for item in payload.get("items") or []:
            if item.get("event_type") == "log.text":
                lines.append(str(item.get("message") or ""))
                continue
            lines.append(
                f"{item.get('ts') or ''} [{item.get('level') or 'INFO'}] "
                f"{item.get('message') or ''}"
            )
        return "\n".join(lines)
    return ""
