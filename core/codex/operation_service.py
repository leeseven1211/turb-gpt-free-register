# -*- coding: utf-8 -*-
"""Codex OAuth 唯一调度入口。

Web、注册恢复、批量操作和 CLI 都只创建 operation task/run；执行阶段通过数据库
认领、账号租约和取消令牌协调，不再向 Python 线程异步注入异常。
"""
from __future__ import annotations

import json
import logging
import sys
import threading
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, Iterable

from contracts.operation_drivers import registration_codex_driver
from core.storage import accounts as db
from core.storage.operations import runtime as operation_task_store
from core.operations import run_log as task_run_log
from core.operations import task_gateway
from core.operations.diagnostics.adapters import codex as diagnostics
from core.operations.proxy_resources import capture_proxy_pool_child
from core.operations.runtime import CancellationToken, OperationCancelled, operation_context
from core.operations.executor import configured_workers
from core.operations.executor import executor as _EXECUTOR
from core.operations.settlement_contracts import (
    OperationSettlementPending, OperationSettlementConflict, OperationSettlementFenced,
)
from core.runtime.paths import task_log_root

logger = logging.getLogger('core.codex_operation_service')

_LOG_DIR = task_log_root()
_LOCAL_TOKENS: dict[int, CancellationToken] = {}
_LOCAL_TOKENS_LOCK = threading.RLock()
_DISPATCHED_RUNS: set[int] = set()
_DISPATCH_LOCK = threading.RLock()
_CONFIG_SNAPSHOT_PROVIDER: Callable[..., Any] | None = None
_CONFIG_PROVIDER_LOCK = threading.RLock()


class _RouteCleanup:
    """Exact live route handle; the registry retains it until release confirms."""

    def __init__(self, route, run_id: int, resource_id: int | None, *, domain=None) -> None:
        self.route = route
        self.run_id = int(run_id)
        self.resource_id = int(resource_id) if resource_id is not None else None
        self.proxy_pool_child = None
        self.domain = domain
        self.released = False
        self.physical_released = False
        self._provider_returned = False
        lease = getattr(route, "lease", None)
        lease_id = getattr(lease, "lease_id", None)
        metadata = getattr(lease, "metadata", None)
        self._persistent_lease_id = (
            str(lease_id) if lease_id is not None and isinstance(metadata, Mapping)
            and (metadata.get("persistent_lease") or metadata.get("pool_resource_id")) else None
        )
        self._lock = threading.RLock()

    def release(self, *, deadline=None) -> bool:
        with self._lock:
            if self.released:
                return True
            if not self.physical_released:
                if not self._provider_returned:
                    result = self.route.release(reason=f"codex-operation-{self.run_id}")
                    if result is False:
                        raise OperationSettlementPending("Codex route release unconfirmed")
                    self._provider_returned = True
                if self._persistent_lease_id is not None:
                    from core.storage import postgres
                    from core.storage.operations.common import settlement_scope
                    from psycopg.rows import dict_row
                    with settlement_scope(self.domain, deadline=deadline):
                        with postgres.connect(row_factory=dict_row, deadline=deadline) as conn, conn.cursor() as cur:
                            cur.execute(
                                f"SELECT lease_id, state FROM {postgres.qualified('proxy_leases')} WHERE lease_id=%s",
                                (self._persistent_lease_id,),
                            )
                            row = cur.fetchone()
                    if not row or row.get("state") not in {"released", "recent"}:
                        raise OperationSettlementPending("Codex original proxy release unconfirmed")
                self.physical_released = True
            if self.resource_id is not None:
                from core.storage.operations.common import settlement_scope
                with settlement_scope(self.domain, deadline=deadline):
                    if not operation_task_store.release_resource(self.resource_id, state="released"):
                        raise OperationSettlementPending("Codex route resource release unconfirmed")
            self.released = True
            return True


class _CompletionRegistrationPending(task_gateway.OperationLeaseUnavailable):
    """仅补全入口因同账号仍在注册而等待，其他租约错误保留原处理。"""


_ACCOUNT_DEACTIVATED_MARKERS = (
    "account_deactivated",
    "account_deleted",
    "account_banned",
    "账号已废",
    "账号已停用",
    "账号已删除",
    "账号已封禁",
)
_CODEX_FAILURE_DIAGNOSTICS = {
    "codex_consent_unverifiable": {
        "operation": "consent",
        "failure_kind": "next_step_unverifiable",
        "oauth_driver": "protocol",
        "page_path": "/sign-in-with-chatgpt/codex/consent",
    },
    "codex_phone_verification_disabled": {
        "operation": "phone_verification",
        "failure_kind": "phone_verification_disabled",
    },
}
_CODEX_FAILURE_CATEGORIES = {
    "codex_consent_unverifiable": "auth",
    "codex_phone_verification_disabled": "configuration",
}

# C's schema snapshot is intentionally broad because it is also consumed by
# the configuration UI.  A Codex operation must capture only the choices that
# its execution boundary can use.  Keep the translation here so the task
# payload remains stable while C evolves its schema names.
_SNAPSHOT_MISSING = object()
_SNAPSHOT_REVISION_KEY = "config_snapshot_revision"
_ACCOUNT_PROXY_MODE_KEYS = {
    "password": ("ACCOUNT_PASSWORD_PROXY_MODE", "password_proxy_mode"),
    "twofa": ("ACCOUNT_2FA_PROXY_MODE", "twofa_proxy_mode"),
    "plan_check": ("ACCOUNT_PLAN_CHECK_PROXY_MODE", "plan_check_proxy_mode"),
    "live_check": ("ACCOUNT_LIVE_CHECK_PROXY_MODE", "live_check_proxy_mode"),
    "refresh_at": ("ACCOUNT_REFRESH_AT_PROXY_MODE", "refresh_at_proxy_mode"),
    "codex": ("ACCOUNT_CODEX_PROXY_MODE", "codex_proxy_mode"),
}


def _is_confirmed_account_deactivation(result: Mapping[str, Any]) -> bool:
    evidence = " ".join(
        str(result.get(key) or "")
        for key in ("status", "error_code", "error", "reason", "message")
    ).casefold()
    return any(marker.casefold() in evidence for marker in _ACCOUNT_DEACTIVATED_MARKERS)


def _safe_codex_failure_details(result: Mapping[str, Any]) -> dict[str, Any]:
    """只持久化已知原因和固定诊断值，不透传驱动返回的认证上下文。"""
    cause_code = result.get("cause_code")
    if isinstance(cause_code, str) and cause_code in {
        "codex_workspace_missing", "codex_workspace_ambiguous",
        "codex_workspace_mismatch", "codex_workspace_unconfirmed",
    }:
        return {"cause_code": cause_code, "error_category": "auth"}
    if cause_code == "codex_phone_verification_failed":
        from core.codex.phone_errors import safe_phone_diagnostics

        safe: dict[str, Any] = {"cause_code": cause_code}
        if result.get("error_category") == "external":
            safe["error_category"] = "external"
        diagnostics = safe_phone_diagnostics(result.get("auth_diagnostics"))
        if diagnostics:
            safe["auth_diagnostics"] = diagnostics
        return safe
    if not isinstance(cause_code, str) or cause_code not in _CODEX_FAILURE_DIAGNOSTICS:
        return {}
    safe: dict[str, Any] = {"cause_code": cause_code}
    category = _CODEX_FAILURE_CATEGORIES[cause_code]
    if result.get("error_category") == category:
        safe["error_category"] = category
    diagnostics = result.get("auth_diagnostics")
    if isinstance(diagnostics, Mapping):
        allowed = _CODEX_FAILURE_DIAGNOSTICS[cause_code]
        selected = {
            key: expected
            for key, expected in allowed.items()
            if isinstance(diagnostics.get(key), str) and diagnostics.get(key) == expected
        }
        if selected:
            safe["auth_diagnostics"] = selected
    return safe


def classify_codex_operation_result(
    result: Mapping[str, Any],
    *,
    confirmed: bool,
    callback_submitted: bool,
    existing_valid: bool,
) -> tuple[str, str | None, str | None]:
    """Classify the OAuth result before remote-receipt safeguards run.

    A provider can wrap a confirmed account-deactivation response as
    ``attention_required``. Stable deactivation evidence is terminal, while a
    normal callback or pending receipt remains recoverable.
    """
    if confirmed and result.get("ok"):
        return "success", "valid", None
    result_status = str(result.get("status") or "").casefold()
    if result_status == "deactivated" or _is_confirmed_account_deactivation(result):
        return "deactivated", "deactivated", str(result.get("message") or "账号已停用")
    if result_status == "attention_required" or callback_submitted:
        return (
            "attention_required",
            "valid" if existing_valid else "pending_confirmation",
            str(result.get("message") or "远端凭证待确认"),
        )
    return "failed", "valid" if existing_valid else None, str(result.get("message") or "Codex OAuth 失败")


def log_path(email: str) -> Path:
    safe = str(email or "").replace("/", "_").replace("\\", "_").replace(":", "_")
    return _LOG_DIR / f"codex-retry-{safe}.log"


def _executor():
    """Compatibility accessor for the shared account-operation executor."""
    return _EXECUTOR


def _feature_ready(snapshot: Mapping[str, Any] | None = None) -> tuple[bool, str]:
    from core.runtime.capabilities import require_feature

    return require_feature("codex_retry", driver=str(snapshot.get("oauth_driver") or "protocol") if snapshot else None)


def _deployment_unavailable(snapshot: Mapping[str, Any]) -> dict | None:
    from core.runtime.capabilities import browser_operation_unavailable

    return browser_operation_unavailable(str(snapshot.get("oauth_driver") or "protocol"))


def set_config_snapshot_provider(provider: Callable[..., Any] | None) -> None:
    """Install C's immutable non-sensitive snapshot provider at the boundary.

    The provider is intentionally dependency-injected: this service does not
    define configuration fields or persist secrets.  It may accept the
    ``driver_override`` keyword and return either a values mapping or
    ``ConfigSnapshot`` (or a compatible mapping) is preferred. The current
    config reader remains a compatibility fallback until C's schema module is
    present in this checkout.
    """
    global _CONFIG_SNAPSHOT_PROVIDER
    with _CONFIG_PROVIDER_LOCK:
        _CONFIG_SNAPSHOT_PROVIDER = provider


def _legacy_config_snapshot(driver_override: str | None = None) -> dict:
    """Compatibility reader for deployments before C's provider is installed."""
    from config import codex as cfg
    from config import account as account_cfg
    from config import proxy as proxy_cfg
    from config import roxybrowser as roxy_cfg

    driver = str(
        driver_override if driver_override is not None
        else getattr(cfg, "CODEX_OAUTH_DRIVER", "protocol")
    ).strip().lower()
    if driver == "same_as_registration":
        driver = str(getattr(roxy_cfg, "REGISTRATION_DRIVER", "protocol") or "protocol").strip().lower()
        driver = registration_codex_driver(driver)
    return {
        "oauth_driver": driver,
        "auth_source": str(getattr(cfg, "CODEX_AUTH_URL_SOURCE", "cpa") or "cpa").strip().lower(),
        "auto_upload_sub2api": bool(getattr(cfg, "CODEX_OAUTH_AUTO_UPLOAD_SUB2API", False)),
        "phone_enabled": bool(getattr(cfg, "CODEX_PHONE_ENABLED", True)),
        "sms_provider": str(getattr(cfg, "SMS_PROVIDER", "grizzly") or "grizzly").strip().lower(),
        "sms_country": str(getattr(cfg, "SMS_COUNTRY", "") or ""),
        "account_proxy_mode": str(
            getattr(account_cfg, "ACCOUNT_CODEX_PROXY_MODE", None)
            or getattr(proxy_cfg, "ACCOUNT_ACTION_PROXY_MODE", "registration")
            or "registration"
        ),
        "account_proxy_modes": {
            "password": str(getattr(account_cfg, "ACCOUNT_PASSWORD_PROXY_MODE", "registration") or "registration"),
            "twofa": str(getattr(account_cfg, "ACCOUNT_2FA_PROXY_MODE", "registration") or "registration"),
            "plan_check": str(getattr(account_cfg, "ACCOUNT_PLAN_CHECK_PROXY_MODE", "direct") or "direct"),
            "live_check": str(getattr(account_cfg, "ACCOUNT_LIVE_CHECK_PROXY_MODE", "direct") or "direct"),
            "refresh_at": str(getattr(account_cfg, "ACCOUNT_REFRESH_AT_PROXY_MODE", "registration") or "registration"),
            "codex": str(getattr(account_cfg, "ACCOUNT_CODEX_PROXY_MODE", "registration") or "registration"),
        },
    }


def _snapshot_payload(raw: Any) -> tuple[dict, object | None]:
    """Normalize C's immutable ConfigSnapshot without retaining its object.

    C's ``as_dict`` deliberately returns the thawed values only, so read the
    revision before calling it.  The recursive thaw also handles a compatible
    provider that exposes nested ``MappingProxyType`` values; ``deepcopy``
    cannot copy those proxies directly.
    """
    revision = getattr(raw, "revision", _SNAPSHOT_MISSING)
    if isinstance(raw, Mapping):
        payload = _thaw_snapshot_value(raw)
        revision = payload.get("revision", revision)
        if revision is _SNAPSHOT_MISSING or revision is None:
            # Test/rolling providers from before C's revision contract may
            # still publish one of these envelope names.  Do not use these
            # aliases for the real ConfigSnapshot object.
            revision = payload.get("version")
            if revision is None:
                revision = payload.get("config_version")
        values = payload.get("values")
        if values is None:
            values = payload.get("snapshot")
        values = values if isinstance(values, Mapping) else payload
    else:
        as_dict = getattr(raw, "as_dict", None)
        values = as_dict() if callable(as_dict) else getattr(raw, "values", None)
    if not isinstance(values, Mapping):
        raise TypeError("配置 snapshot 必须提供 Mapping values")
    return _thaw_snapshot_value(values), (
        None if revision is _SNAPSHOT_MISSING else revision
    )


def _thaw_snapshot_value(value: Any) -> Any:
    """Copy ordinary snapshot containers without copying mapping proxies."""
    if isinstance(value, Mapping):
        return {key: _thaw_snapshot_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_thaw_snapshot_value(item) for item in value]
    if isinstance(value, (set, frozenset)):
        return {_thaw_snapshot_value(item) for item in value}
    return value


def _snapshot_value(values: Mapping[str, Any], *keys: str, default: Any = None) -> Any:
    for key in keys:
        if key in values:
            return values[key]
    return default


def _snapshot_text(value: Any, default: str, *, lower: bool = False) -> str:
    text = str(value if value is not None else default).strip()
    return text.lower() if lower else text


def _registration_driver_for_snapshot(values: Mapping[str, Any]) -> str:
    configured = _snapshot_value(
        values,
        "REGISTRATION_DRIVER",
        "registration_driver",
        default=None,
    )
    if configured is None or not str(configured).strip():
        # This fallback is only for old injected/partial providers.  The real
        # C snapshot contains REGISTRATION_DRIVER and is resolved without
        # consulting mutable module globals.
        try:
            from config import roxybrowser as roxy_cfg

            configured = getattr(roxy_cfg, "REGISTRATION_DRIVER", "protocol")
        except (ImportError, AttributeError):
            configured = "protocol"
    return _snapshot_text(configured, "protocol", lower=True)


def _project_config_snapshot(
    values: Mapping[str, Any],
    revision: object | None,
    *,
    driver_override: str | None = None,
) -> dict[str, Any]:
    """Project C's uppercase schema values into the execution snapshot.

    The returned mapping is the only representation persisted in an
    operation task.  In particular, it intentionally excludes C's ``sources``
    and every unrelated non-sensitive schema field.
    """
    override = driver_override
    configured_driver = _snapshot_value(
        values,
        "CODEX_OAUTH_DRIVER",
        "oauth_driver",
        default="protocol",
    )
    driver = _snapshot_text(
        configured_driver if override is None else override,
        "protocol",
        lower=True,
    )
    if driver == "same_as_registration":
        driver = registration_codex_driver(_registration_driver_for_snapshot(values))

    action_proxy = _snapshot_value(
        values,
        "ACCOUNT_ACTION_PROXY_MODE",
        "account_proxy_mode",
        default="registration",
    )
    codex_proxy = _snapshot_value(
        values,
        "ACCOUNT_CODEX_PROXY_MODE",
        "codex_proxy_mode",
        default=None,
    )
    effective_codex_proxy = codex_proxy
    # C publishes both the newer purpose-specific key and the historical
    # ACCOUNT_ACTION_PROXY_MODE key.  If the newer value is still its default
    # and the legacy value is explicitly non-default, retain the old env
    # compatibility behavior; a purpose-specific non-default always wins.
    if (
        effective_codex_proxy is None
        or (
            str(effective_codex_proxy).strip().lower() in {"", "registration"}
            and str(action_proxy or "").strip().lower() not in {"", "registration"}
        )
    ):
        effective_codex_proxy = action_proxy
    modes: dict[str, str] = {}
    nested_modes = _snapshot_value(values, "account_proxy_modes", default=None)
    if isinstance(nested_modes, Mapping):
        nested_modes = _thaw_snapshot_value(nested_modes)
    else:
        nested_modes = {}
    for name, keys in _ACCOUNT_PROXY_MODE_KEYS.items():
        value = _snapshot_value(values, *keys, default=None)
        if value is None:
            value = _snapshot_value(nested_modes, name, default=None)
        if value is None and name == "codex":
            value = effective_codex_proxy
        if value is None:
            value = "direct" if name in {"plan_check", "live_check"} else "registration"
        modes[name] = str(value or ("direct" if name in {"plan_check", "live_check"} else "registration"))

    output: dict[str, Any] = {
        "oauth_driver": driver,
        "auth_source": _snapshot_text(
            _snapshot_value(values, "CODEX_AUTH_URL_SOURCE", "auth_source", default="cpa"),
            "cpa",
            lower=True,
        ),
        "phone_enabled": bool(_snapshot_value(
            values, "CODEX_PHONE_ENABLED", "phone_enabled", default=True,
        )),
        "sms_provider": _snapshot_text(
            _snapshot_value(values, "SMS_PROVIDER", "sms_provider", default="grizzly"),
            "grizzly",
            lower=True,
        ),
        "sms_country": str(
            _snapshot_value(values, "SMS_COUNTRY", "sms_country", default="") or ""
        ),
        "account_proxy_mode": str(effective_codex_proxy or action_proxy or "registration"),
        "account_proxy_modes": modes,
        "auto_upload_sub2api": bool(_snapshot_value(
            values, "CODEX_OAUTH_AUTO_UPLOAD_SUB2API", "auto_upload_sub2api", default=False,
        )),
    }
    if revision is not None:
        output[_SNAPSHOT_REVISION_KEY] = revision
    return output


def _schema_config_snapshot(driver_override: str | None = None) -> dict | None:
    """Read the pluggable, atomic non-sensitive snapshot supplied by C."""
    try:
        from config import schema
    except ImportError:
        return None
    provider = getattr(schema, "non_sensitive_snapshot", None)
    if provider is None:
        return None
    values, revision = _snapshot_payload(provider())
    return _project_config_snapshot(values, revision, driver_override=driver_override)


def _config_snapshot(driver_override: str | None = None) -> dict:
    """Return a copied, revision-carrying non-sensitive execution snapshot."""
    with _CONFIG_PROVIDER_LOCK:
        provider = _CONFIG_SNAPSHOT_PROVIDER
    if provider is None:
        schema_snapshot = _schema_config_snapshot(driver_override)
        return schema_snapshot if schema_snapshot is not None else _legacy_config_snapshot(driver_override)
    try:
        raw = provider(driver_override=driver_override)
    except TypeError:
        raw = provider()
    values, revision = _snapshot_payload(raw)
    return _project_config_snapshot(values, revision, driver_override=driver_override)


def _append_log(email: str, message: str, *, clear: bool = False) -> None:
    path = log_path(email)
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = "w" if clear else "a"
    with path.open(mode, encoding="utf-8") as handle:
        handle.write(str(message).rstrip() + "\n")


def _forget_dispatched(run_id: int) -> None:
    with _DISPATCH_LOCK:
        _DISPATCHED_RUNS.discard(int(run_id))
    task_gateway.release_dispatch(int(run_id))


def _dispatch(run_id: int) -> bool:
    """任务已持久入队；仅唤醒统一调度，禁止直接提交绕过准入。"""
    if int(run_id) <= 0:
        return False
    start_dispatcher()
    task_gateway.notify_dispatch()
    return True


def _dispatch_bulk(run_ids: list[int], workers: int | None = None) -> None:
    """整批保留数据库队列，不向线程池压入未获许可的任务。"""
    if run_ids:
        start_dispatcher()
        task_gateway.notify_dispatch()


def _dispatch_queued_once(*, scan_limit: int | None = None) -> int:
    """Seed the gateway's registered task-type dispatcher once."""
    return task_gateway.dispatch_registered_once(limit=scan_limit)


def _retry_operation_action(task: Mapping[str, Any]) -> dict:
    return retry_task(int(task["id"]), trigger="manual_retry")


def _stop_operation_action(task: Mapping[str, Any], *, force: bool) -> dict:
    active = next((
        run for run in reversed(task.get("runs") or [])
        if run.get("status") in {"queued", "running", "stopping", "cancelling", "settling", "waiting"}
    ), None)
    if not active:
        return {"ok": True, "state": "empty", "message": "任务没有活跃 attempt"}
    if force:
        return terminate(run_id=int(active["id"]))
    kwargs = {"run_id": int(active["id"])}
    if task.get("_expected_run_status"):
        kwargs["expected_status"] = task["_expected_run_status"]
    return request_cancel(**kwargs)


def _cancel_operation_action(task: Mapping[str, Any]) -> dict:
    return _stop_operation_action(task, force=False)


def _terminate_operation_action(task: Mapping[str, Any]) -> dict:
    return _stop_operation_action(task, force=True)


def register_actions() -> None:
    """Retain Codex account-state updates without starting its dispatcher."""
    task_gateway.register_operation_actions(
        "codex_retry", retry_handler=_retry_operation_action,
        cancel_handler=_cancel_operation_action, terminate_handler=_terminate_operation_action,
    )


def register_handler() -> None:
    task_gateway.register_dispatch_handler("codex_retry", _execute_run)
    register_actions()


def start_dispatcher() -> bool:
    """Register Codex and start the shared task-type dispatcher."""
    from core.runtime.execution_access import component_start_allowed
    if not component_start_allowed():
        return False
    register_handler()
    return task_gateway.start_dispatcher()


def stop_dispatcher(*, timeout: float = 2.0) -> bool:
    return task_gateway.stop_dispatcher(timeout=timeout)


def dispatcher_status() -> dict[str, object]:
    return task_gateway.dispatcher_status()


def _duplicate_result(account_id: int) -> dict:
    active = operation_task_store.active_run_for_account(account_id)
    return {
        "accepted": False,
        "busy": True,
        "error": "该账号已有排队或运行中的账号操作",
        "task_id": int(active.get("task_id") or 0) or None if active else None,
        "run_id": int(active.get("id") or 0) or None if active else None,
        "status": str(active.get("status") or "") if active else "",
    }


def submit(
    email: str,
    *,
    trigger: str = "manual",
    parent_task_id: int | None = None,
    batch_id: int | None = None,
    batch_ordinal: int | None = None,
    dispatch: bool = True,
    driver: str | None = None,
    idempotency_key: str | None = None,
    completion_auth: bool = False,
    sub2api_targets: Mapping[str, Any] | None = None,
    config_snapshot: Mapping[str, Any] | None = None,
    source_job_id: int | None = None,
) -> dict:
    """提交一个 Codex OAuth 逻辑任务和第一次 attempt。"""
    email = str(email or "").strip()
    if not email:
        return {"accepted": False, "error": "email 为空"}
    account = db.get_account_by_email(email)
    if not account:
        return {"accepted": False, "error": f"账号不存在: {email}"}
    account_id = int(account.get("id") or 0)
    if db.account_is_deactivated(account):
        return {"accepted": False, "error": "账号已废号，不能补跑 Codex"}
    snapshot = dict(config_snapshot) if config_snapshot is not None else _config_snapshot(driver_override=driver)
    unavailable = _deployment_unavailable(snapshot)
    if unavailable:
        return unavailable
    enabled, reason = _feature_ready(snapshot)
    if not enabled:
        return {"accepted": False, "feature": "codex_retry", "error": reason, "unavailable": True}
    try:
        created = operation_task_store.create_runtime_task(
            task_type="codex_retry",
            account_id=account_id,
            email=email,
            trigger=trigger,
            parent_task_id=parent_task_id,
            batch_id=batch_id,
            batch_ordinal=batch_ordinal,
            data={
                "config_snapshot": snapshot,
                **({"completion_auth": True} if completion_auth else {}),
                **({"sub2api_targets": dict(sub2api_targets)} if sub2api_targets else {}),
                **({"source_job_id": int(source_job_id)} if source_job_id is not None else {}),
            },
            idempotency_key=idempotency_key,
        )
    except Exception as exc:
        # 活跃 run 的部分唯一索引是跨进程防重事实；不再依赖进程内 email set。
        if "uq_operation_runs_active_account_family" in str(exc) or "duplicate key" in str(exc).lower():
            return _duplicate_result(account_id)
        logger.exception("创建 Codex operation 失败：email=%s", email)
        return {"accepted": False, "error": f"创建任务失败：{type(exc).__name__}: {exc}"}
    if created.get("idempotent"):
        existing_run = created.get("run") if isinstance(created.get("run"), dict) else {}
        existing_status = str(existing_run.get("status") or created.get("status") or "queued")
        return {
            "accepted": True,
            "busy": existing_status in {"queued", "running", "cancelling", "settling", "waiting"},
            "reused": True,
            "task_id": int(created["id"]),
            "run_id": int(existing_run.get("id") or 0) or None,
            "account_id": account_id,
            "email": email,
            "status": existing_status,
            "trigger": str(trigger or "manual"),
        }
    run = created["run"]
    run_id = int(run["id"])
    db.update_account_codex_operation_state(
        email,
        execution_status="queued",
        active_run_id=run_id,
    )
    task_run_log.append(
        run.get("log_file"), level="INFO", message="Codex operation 已进入数据库队列",
        task_id=int(created["id"]), run_id=run_id, stage="queued", event_type="note.info",
    )
    if dispatch:
        _dispatch(run_id)
        task_gateway.notify_dispatch()
    return {
        "accepted": True,
        "busy": False,
        "task_id": int(created["id"]),
        "run_id": run_id,
        "account_id": account_id,
        "email": email,
        "status": "queued",
        "trigger": str(trigger or "manual"),
    }


def enqueue_oauth(
    account_id: int,
    *,
    trigger: str = "sub2api_monitor",
    remote_account_ids: list[int] | None = None,
    backend_identity: str | None = None,
) -> dict:
    """异常巡检复用既有 OAuth 任务，仅附加原远端账号同步目标。"""
    from core.integrations.sub2api import client

    account = db.get_account(int(account_id)) or {}
    if not account:
        return {"accepted": False, "error_code": "account_missing", "error": "本地账号不存在"}
    if not remote_account_ids or any(type(item) is not int or item <= 0 for item in remote_account_ids):
        return {"accepted": False, "error_code": "sub2api_target_missing", "error": "巡检重授权缺少有效远端账号 ID"}
    targets = {
        "backend_identity": backend_identity or client.configured_backend_identity(),
        "remote_account_ids": list(dict.fromkeys(int(item) for item in (remote_account_ids or []) if int(item) > 0)),
    }
    return submit(
        str(account.get("email") or ""), trigger=trigger,
        completion_auth=False, sub2api_targets=targets,
    )


def submit_bulk(
    account_ids: Iterable[int],
    *,
    trigger: str = "manual_bulk",
    title: str = "批量补跑 Codex OAuth",
    workers: int | None = None,
) -> dict:
    from core.codex.bulk_submission import submit_reauthorization

    return submit_reauthorization(account_ids=account_ids, trigger=trigger, title=title)


def session_diagnostic_target_supported(task: Mapping[str, Any], driver: str | None) -> bool:
    """诊断只作用于手动选择的单个原生协议任务，不续接批量或父子任务。"""
    if (task.get("source_system") != "native_operations" or task.get("task_type") != "codex_retry"
            or driver != "protocol"):
        return False
    for item in (task, *(task.get("runs") or [])):
        if not isinstance(item, Mapping):
            continue
        if any(item.get(key) for key in ("parent_task_id", "bulk_batch_id", "bulk_round_id", "bulk_target_id")):
            return False
        data = item.get("data")
        if isinstance(data, Mapping) and data.get("bulk_target_round_id"):
            return False
    return True


def retry_task(
    task_id: int,
    *,
    trigger: str = "manual_retry",
    driver: str | None = None,
    diagnostic_after_mfa: bool = False,
) -> dict:
    if type(diagnostic_after_mfa) is not bool:
        return {"accepted": False, "error": "diagnostic_after_mfa 必须是布尔值"}
    if driver is not None and (not isinstance(driver, str) or driver not in {"roxy", "protocol"}):
        return {"accepted": False, "error": "driver 只能是 roxy 或 protocol"}
    task = operation_task_store.get_task(int(task_id))
    if not task:
        return {"accepted": False, "error": "任务不存在"}
    if diagnostic_after_mfa:
        if not session_diagnostic_target_supported(task, driver):
            return {"accepted": False, "error": "MFA 诊断仅支持单条非批量原生 Codex protocol 补跑任务"}
    else:
        from core.bulk_operations.execution import retry_managed
        managed_retry = retry_managed(task)
        if managed_retry is not None:
            return managed_retry
    if str(task.get("source_system") or "") != "native_operations":
        return {"accepted": False, "error": "该历史任务尚未迁移为原生运行任务"}
    if driver is not None and str(task.get("task_type") or "") != "codex_retry":
        return {"accepted": False, "error": "只有 Codex 补跑任务支持指定 driver"}
    account_id = int(task.get("account_id") or 0)
    account = db.get_account(account_id) if account_id else None
    if task_gateway.operation_is_deactivated(task) or db.account_is_deactivated(account):
        return {"accepted": False, "deactivated": True, "error": "账号已废号，不能重跑 Codex"}
    if operation_task_store.active_run_for_account(account_id):
        return _duplicate_result(account_id)
    snapshot = _config_snapshot(driver_override=driver)
    if diagnostic_after_mfa:
        snapshot = {**snapshot, "diagnostic_after_mfa": True}
    unavailable = _deployment_unavailable(snapshot)
    if unavailable:
        return unavailable
    enabled, reason = _feature_ready(snapshot)
    if not enabled:
        return {"accepted": False, "feature": "codex_retry", "error": reason, "unavailable": True}
    try:
        run = operation_task_store.retry_runtime_task(
            int(task_id),
            trigger=trigger,
            data={"config_snapshot": snapshot},
        )
    except (LookupError, ValueError) as exc:
        return {"accepted": False, "error": str(exc)}
    email = str(task.get("email_snapshot") or "")
    run_id = int(run["id"])
    db.update_account_codex_operation_state(email, execution_status="queued", active_run_id=run_id)
    task_run_log.append(
        run.get("log_file"), level="INFO", message="Codex operation 作为新 Run 进入队列",
        task_id=int(task_id), run_id=run_id, stage="queued", event_type="retry.scheduled",
    )
    _dispatch(run_id)
    return {"accepted": True, "task_id": int(task_id), "run_id": run_id, "account_id": account_id, "email": email, "status": "queued"}


def request_cancel(
    *,
    run_id: int | None = None,
    email: str = "",
    account_id: int | None = None,
    expected_status: str | None = None,
) -> dict:
    if run_id is None:
        if account_id is None and email:
            account = db.get_account_by_email(email) or {}
            account_id = int(account.get("id") or 0) or None
        if not account_id:
            return {"ok": False, "error": "未找到账号"}
        active = operation_task_store.active_run_for_account(int(account_id))
        if not active:
            return {"ok": True, "running": False, "state": "empty", "message": "没有排队或运行中的账号操作"}
        run_id = int(active["id"])
        email = str(active.get("email_snapshot") or email)
    try:
        run = operation_task_store.request_run_cancel(
            int(run_id),
            reason="用户手动停止 Codex 补跑",
            expected_status=expected_status,
        )
    except LookupError as exc:
        return {"ok": False, "error": str(exc)}
    if run.get("cancel_skipped"):
        return {"ok": False, **run}
    with _LOCAL_TOKENS_LOCK:
        token = _LOCAL_TOKENS.get(int(run_id))
        if token:
            token.request_local()
    if not email:
        current = operation_task_store.get_run(int(run_id)) or {}
        email = str(current.get("email_snapshot") or "")
    if email:
        terminal = str(run.get("status") or "") == "cancelled"
        db.update_account_codex_operation_state(
            email,
            execution_status="empty" if terminal else "cancelling",
            last_run_status="cancelled" if terminal else None,
            error="用户手动停止 Codex 补跑",
            active_run_id=0 if terminal else int(run_id),
        )
        task_run_log.append(
            run.get("log_file"), level="WARNING", message="已请求协作式取消",
            task_id=int(run.get("task_id") or 0) or None, run_id=int(run_id),
            stage="cancelling", event_type="run.cancel_requested",
        )
    return {
        "ok": True,
        "run_id": int(run_id),
        "running": str(run.get("status") or "") != "cancelled",
        "state": str(run.get("status") or "cancelling"),
        "message": "已记录停止请求，任务将在安全检查点收口",
    }


def terminate(*, run_id: int | None = None, email: str = "", account_id: int | None = None) -> dict:
    """强制收口 Codex durable Run，同时同步账号侧投影。"""
    if run_id is None:
        if account_id is None and email:
            account = db.get_account_by_email(email) or {}
            account_id = int(account.get("id") or 0) or None
        if not account_id:
            return {"ok": False, "error": "未找到账号"}
        active = operation_task_store.active_run_for_account(int(account_id))
        if not active:
            return {"ok": True, "running": False, "state": "empty", "message": "没有排队或运行中的账号操作"}
        run_id = int(active["id"])
        email = str(active.get("email_snapshot") or email)
    try:
        run = operation_task_store.terminate_run(int(run_id), reason="用户手动终止 Codex 补跑")
    except LookupError as exc:
        return {"ok": False, "error": str(exc)}
    with _LOCAL_TOKENS_LOCK:
        token = _LOCAL_TOKENS.get(int(run_id))
        if token:
            token.request_local()
    if not email:
        current = operation_task_store.get_run(int(run_id)) or {}
        email = str(current.get("email_snapshot") or "")
    state = str(run.get("status") or "stopped")
    terminal = state not in {"queued", "running", "cancelling", "settling", "stopping", "waiting"}
    if email:
        db.update_account_codex_operation_state(
            email,
            execution_status="empty" if terminal else state,
            last_run_status=state if terminal else None,
            error="用户手动终止 Codex 补跑",
            active_run_id=0 if terminal else int(run_id),
        )
    return {
        "ok": True,
        "run_id": int(run_id),
        "running": not terminal,
        "state": state,
        "message": "任务已取消" if state == "cancelled" else "任务已终止",
    }


def is_retrying(email: str) -> bool:
    account = db.get_account_by_email(str(email or "")) or {}
    account_id = int(account.get("id") or 0)
    return bool(account_id and operation_task_store.active_run_for_account(account_id))


def resume_queued(*, limit: int | None = None) -> int:
    """启动 durable dispatcher and seed the queue without a 500-row ceiling."""
    start_dispatcher()
    submitted = _dispatch_queued_once(scan_limit=limit)
    task_gateway.notify_dispatch()
    return submitted


def _execute_run(run_id: int) -> dict:
    from core.operations import concurrency

    execution = concurrency.current_execution()
    if execution is None:
        run = operation_task_store.get_run(int(run_id))
        if not run:
            return {"status": "not_claimed", "run_id": run_id}
        admission = task_gateway.admit_operation_run(run)
        if not admission.admitted:
            return {"status": "queued", "run_id": run_id, "blocked_by": list(admission.blocked_by)}
        return task_gateway.execute_admitted(admission.context, lambda: _execute_run(run_id))
    if int(execution.claimed_run.get("id") or 0) != int(run_id) or not concurrency.validate_execution(execution):
        return {"status": "fenced", "run_id": run_id, "reason": "permit_owner_lost"}
    if execution.claimed_run.get("_deactivated_before_execution"):
        context = task_gateway.OperationHandlerContext(execution.claimed_run, execution_id=execution.execution_id)
        context.finish(status="deactivated", message="账号已确认停用，队列任务未执行",
                       result_summary={"status": "deactivated", "reason": "account_deactivated_before_execution"})
        return {"status": "deactivated", "run_id": run_id}
    return _execute_claimed_run(run_id, execution)


def _execute_claimed_run(run_id: int, execution) -> dict:
    context = task_gateway.OperationHandlerContext(execution.claimed_run, execution_id=execution.execution_id)
    with context.storage_scope():
        result = _execute_claimed_run_with_context(run_id, execution, context)
    if context.last_result is not None:
        actual = context.last_result
        status = "attention_required" if actual.status == "request_unknown" else actual.status
        result = {**result, "status": status, "ok": status == "success"}
        if actual.message:
            result["message"] = actual.message
        if actual.error:
            result["error"] = actual.error
    return result


def _execute_claimed_run_with_context(run_id: int, execution, settlement_context) -> dict:
    execution_id = execution.execution_id
    run = execution.claimed_run
    current = operation_task_store.get_run(run_id) or run
    email = str(current.get("email_snapshot") or "")
    account_id = int(current.get("account_id") or 0)
    task_trigger = str(current.get("trigger") or "").strip()
    cancellation_token = str(current.get("cancellation_token") or "")
    token = CancellationToken(
        run_id=run_id,
        token=cancellation_token,
        checker=operation_task_store.is_run_cancel_requested,
    )
    lease_token = ""
    lease_guard: task_gateway.OperationLease | None = None
    remote_intent_started = False
    remote_receipt_state: str | None = None
    route = None
    route_resource_id: int | None = None
    route_cleanup: _RouteCleanup | None = None
    result: dict = {"status": "failed", "ok": False, "message": "OAuth 未返回结果"}
    workspace_target = None
    preflight_open = True
    network_open = False
    browser_open = False
    oauth_observer = diagnostics.OAuthObservation()
    observed_writeback: bool | None = None
    observed_readback: bool | None = None
    root_logger = logging.getLogger()
    file_handler: logging.Handler | None = None

    def report(**event):
        stage = str(event.get("stage") or "event")
        task_run_log.set_current_stage(
            stage,
            task_id=int(current.get("task_id")) if current.get("task_id") else None,
            run_id=run_id,
        )
        persisted = operation_task_store.append_runtime_event(run_id, **event)
        if isinstance(persisted, dict):
            task_run_log.set_current_stage(
                stage,
                event_id=persisted.get("event_id", persisted.get("id")),
                event_uuid=persisted.get("event_uuid"),
                source_event_id=persisted.get("source_event_id"),
                source_system=persisted.get("source_system"),
                main_step_id=persisted.get("main_step_id"),
            )
        return persisted

    def _finish_fenced(
        status: str,
        *,
        message: str = "",
        error: str | None = None,
        summary: Mapping[str, Any] | None = None,
        diagnostic_control: str | None = None,
    ) -> bool:
        values = dict(summary or {})
        values.setdefault("execution_id", execution_id)
        values.setdefault("lease_owner", execution_id)
        diagnostic = oauth_observer.finish(result, status=status, summary=values, writeback=observed_writeback,
                                           readback=observed_readback, control=diagnostic_control)
        settlement_context.finish(status=status, message=message, error=error, result_summary=values,
                                  diagnostic=diagnostic)
        return True

    with _LOCAL_TOKENS_LOCK:
        _LOCAL_TOKENS[run_id] = token
    try:
        worker_name = threading.current_thread().name
        worker_thread_id = threading.get_ident()
        file_handler = task_run_log.TaskRunLogHandler(
            str(current.get("log_file") or ""),
            task_id=int(current["task_id"]),
            run_id=run_id,
            stage="codex",
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.addFilter(lambda record: record.thread == worker_thread_id)
        root_logger.addHandler(file_handler)
        lease_guard = settlement_context.acquire_lease(
            resource_family=str(current.get("resource_family") or "openai_interactive"),
            ttl_seconds=600, scope_kind="final",
        )
        lease_token = lease_guard.token
        raw_data = current.get("data") if isinstance(current.get("data"), dict) else {}
        if raw_data.get("completion_auth"):
            from core.accounts.completion import active_registration_job

            if active_registration_job(account_id, email):
                raise _CompletionRegistrationPending(
                    "该账号仍有注册任务正在执行，等待注册结束后补全账号"
                )
        db.update_account_codex_operation_state(email, execution_status="running", active_run_id=run_id)
        with operation_context(token, reporter=report):
            report(stage="preflight", message="开始执行统一配置预检", state="running")
            snapshot = dict(raw_data.get("config_snapshot") or {}) if isinstance(raw_data.get("config_snapshot"), dict) else _config_snapshot()
            unavailable = _deployment_unavailable(snapshot)
            if unavailable:
                error = RuntimeError(f"{unavailable['error_code']}：{unavailable['error']}")
                error.diagnostic_code = unavailable["error_code"]
                raise error
            enabled, reason = _feature_ready(snapshot)
            if not enabled:
                report(stage="preflight", message=f"配置预检失败：{reason}", state="failed", level="ERROR")
                preflight_open = False
                error = RuntimeError(f"配置预检失败：{reason}")
                error.diagnostic_code = "codex_oauth_unavailable"
                raise error
            if not isinstance(raw_data.get("config_snapshot"), dict):
                # 存量任务没有冻结此开关，不能因升级后的全局设置新增远端写入。
                snapshot["auto_upload_sub2api"] = False
            from core.codex.reauthorization_target import resolve_reauthorization_target

            workspace_target = resolve_reauthorization_target(
                raw_data, db.get_account(account_id) or {"id": account_id}, email,
            )
            report(
                stage="preflight", message="配置与授权工作区预检通过", state="success",
                detail={"config_snapshot": snapshot, "workspace_target": workspace_target},
            )
            preflight_open = False
            token.checkpoint()

            driver = str(snapshot.get("oauth_driver") or "protocol")
            diagnostic_mode = snapshot.get("diagnostic_after_mfa") is True
            if diagnostic_mode and driver != "protocol":
                error = RuntimeError("MFA 诊断仅支持 protocol 驱动")
                error.diagnostic_code = "codex_oauth_diagnostic_driver_invalid"
                raise error
            protocol_driver = driver in {"protocol", "protocol_v2", "protocol_current", "protocol_direct"}
            from core.proxy.account_routes import acquire_account_proxy

            network_open = True
            report(stage="network", message="正在申请账号 OAuth 网络线路", state="running")
            route = acquire_account_proxy(account_id=account_id, email=email, purpose="codex-oauth")
            route_cleanup = _RouteCleanup(
                route, run_id, None, domain=settlement_context.settlement_domain,
            )
            settlement_context.register_cleanup(route_cleanup, key=f"codex-route:{run_id}", blocking=True)
            route_cleanup.proxy_pool_child = capture_proxy_pool_child(
                route, settlement_context,
                actor_scope="owner_process" if protocol_driver else "external",
            )
            public = route.public_dict()
            resource_detail = {
                "execution_id": execution_id,
                "proxy_mode": route.mode,
                "proxy_region": route.region,
                "network_route": public.get("network_route"),
            }
            if route_cleanup.proxy_pool_child is not None:
                resource_detail["proxy_pool_child"] = dict(route_cleanup.proxy_pool_child)
            resource = operation_task_store.register_resource(
                run_id,
                resource_type="proxy_lease",
                provider=str(route.provider or ""),
                external_id=f"codex-route:{execution_id}",
                detail=resource_detail,
            )
            route_resource_id = int(resource["id"])
            route_cleanup.resource_id = route_resource_id
            resource_payload = {
                "resource_id": route_resource_id, "resource_uuid": str(resource["resource_uuid"]),
                "run_id": run_id, "execution_id": execution_id,
            }
            if route_cleanup.proxy_pool_child is not None:
                resource_payload["external_id"] = f"codex-route:{execution_id}"
                resource_payload["proxy_pool_child"] = dict(route_cleanup.proxy_pool_child)
            settlement_context.add_settlement_obligation(
                "resource_release", resource_identity=f"operation-resource:{resource['resource_uuid']}",
                payload=resource_payload,
                blocks_permit=True,
            )
            report(
                stage="network", message="账号 OAuth 网络线路已就绪", state="success",
                detail={
                    "proxy_mode": route.mode,
                    "proxy_provider": route.provider,
                    "proxy_region": route.region,
                    "network_route": public.get("network_route"),
                },
            )
            network_open = False

            if protocol_driver:
                # 协议链路没有浏览器生命周期；明确 skipped，避免保留一个
                # 永远 running 的 browser scope。
                report(
                    stage="browser", message="协议 OAuth 跳过浏览器启动", state="skipped",
                    detail={"oauth_driver": driver, "reason": "protocol_flow"},
                )
            else:
                browser_open = True
                report(stage="browser", message=f"启动 {driver} OAuth 驱动", state="running", detail={"oauth_driver": driver})
            from core.codex.oauth import run_codex_oauth

            remote_intent_started = not diagnostic_mode
            operation_task_store.record_remote_intent(
                run_id,
                execution_id=execution_id,
                lease_token=lease_token,
                action="codex_mfa_session_diagnostic" if diagnostic_mode else "codex_oauth",
                intent_kind="read" if diagnostic_mode else "remote_write",
                request_id=f"codex-oauth:{run_id}",
                detail={"checkpoint": "oauth_request_dispatched", "driver": driver},
            )

            allow_password_reset = not diagnostic_mode and task_trigger == "manual_sub2api_repair"

            def _checkpoint_password_reset(value: str) -> None:
                if not db.update_account_login_password(email, value, source="password_reset"):
                    raise RuntimeError("密码重置提交后写入账号检查点失败")
                report(
                    stage="login_password",
                    message="邮箱重置新密码提交后已写入本地检查点，等待页面确认",
                    state="running",
                    detail={"saved": True, "checkpoint": "password_reset_submitted"},
                )

            try:
                result = diagnostics.observe_oauth(
                    oauth_observer, run_codex_oauth,
                    email,
                    proxy=route.proxy_url if route is not None else None,
                    force=True,
                    driver_override=driver,
                    phone_enabled=snapshot.get("phone_enabled"),
                    allow_password_reset=allow_password_reset,
                    on_password_reset_submitted=(_checkpoint_password_reset if allow_password_reset else None),
                    workspace_target=workspace_target,
                    **({"diagnostic_after_mfa": True} if diagnostic_mode else {}),
                )
            except (OperationCancelled, task_gateway.OperationLeaseLost):
                raise
            except Exception as exc:
                failed_stage = task_run_log.current_context().get("stage") or "auth_url"
                oauth_observer.failure(exc, stage="browser" if browser_open else None)
                report(
                    stage=failed_stage, message="OAuth 驱动执行失败", state="failed", level="ERROR",
                    detail={"error": f"{type(exc).__name__}: {str(exc)[:180]}"},
                )
                browser_open = False
                raise
            if browser_open:
                report(
                    stage="browser", message="OAuth 驱动执行完成", state="success",
                    detail={"oauth_driver": driver, "protocol_flow": protocol_driver},
                )
                browser_open = False
            if diagnostic_mode:
                from core.codex.session_diagnostics import safe_session_diagnostics

                if lease_guard is not None and lease_guard.lost:
                    raise task_gateway.OperationLeaseLost("MFA 诊断期间账号 lease 心跳丢失")
                token.checkpoint()
                complete = result.get("diagnostic_complete") is True
                final_status = "interrupted" if complete else str(result.get("status") or "failed")
                if final_status not in {"interrupted", "failed", "attention_required", "deactivated"}:
                    final_status = "failed"
                message = (
                    "MFA 会话诊断已停止；未申请号码或提交授权 callback" if complete
                    else task_run_log.redact_text(result.get("message") or "MFA 会话诊断在登录阶段结束")
                )
                summary = {
                    "ok": False, "status": final_status, "message": message,
                    "diagnostic_complete": complete, "credential_confirmed": False, "callback_submitted": False,
                    "oauth_driver": driver, "session_diagnostics": safe_session_diagnostics(result.get("session_diagnostics")),
                }
                if result.get("outcome") == "request_unknown":
                    summary.update(outcome="request_unknown", reconcile_required=True)
                db.update_account_codex_operation_state(
                    email, execution_status="empty", last_run_status=final_status, active_run_id=0,
                )
                persisted = _finish_fenced(final_status, message=message, summary=summary)
                return {**summary, "run_id": run_id, "task_persistence_confirmed": persisted}
            confirmed = bool(result.get("credential_confirmed"))
            callback_submitted = bool(result.get("callback_submitted"))
            if callback_submitted or result.get("remote_response_received"):
                remote_receipt_state = "response_received"
                operation_task_store.record_remote_receipt(
                    run_id,
                    execution_id=execution_id,
                    lease_token=lease_token,
                    outcome="response_received",
                    action="codex_oauth",
                    request_id=f"codex-oauth:{run_id}",
                    detail={"callback_submitted": callback_submitted},
                )
            elif result.get("remote_write_rejected"):
                remote_receipt_state = "rejected"
                operation_task_store.record_remote_receipt(
                    run_id,
                    execution_id=execution_id,
                    lease_token=lease_token,
                    outcome="rejected",
                    action="codex_oauth",
                    request_id=f"codex-oauth:{run_id}",
                    detail={"remote_write_rejected": True},
                )
            # callback 之后收到取消信号时不能简单宣称“已取消”：远端可能仍在落凭证。
            if callback_submitted and not confirmed and token.requested(force=True):
                result["status"] = "attention_required"
                result["message"] = "停止请求发生在 callback 提交后；远端凭证状态待确认"
            elif not confirmed:
                token.checkpoint()

            account = db.get_account_by_email(email) or {}
            existing_valid = (
                str(account.get("codex_credential_state") or "").lower() == "valid"
                or str(account.get("codex_status") or "").lower() == "success"
            )
            final_status, credential_state, final_error = classify_codex_operation_result(
                result,
                confirmed=confirmed,
                callback_submitted=callback_submitted,
                existing_valid=existing_valid,
            )
            if final_status == "success":
                report(stage="credential_confirm", message="真实 Codex 凭证已确认", state="success")
            run_summary = {
                "ok": final_status == "success",
                "status": final_status,
                "message": result.get("message"),
                "credential_confirmed": confirmed,
                "callback_submitted": callback_submitted,
                "existing_valid": existing_valid,
                "credential_file": Path(str(result.get("file_path") or "")).name or None,
                "receipt_file": Path(str(result.get("receipt_path") or "")).name or None,
                "oauth_driver": driver,
                "execution_id": execution_id,
                "lease_owner": execution_id,
                "workspace_target": workspace_target,
            }
            run_summary.update(_safe_codex_failure_details(result))
            if lease_guard is not None and lease_guard.lost:
                raise task_gateway.OperationLeaseLost(
                    "Codex OAuth 执行期间账号 lease 心跳丢失"
                )
            if remote_intent_started and remote_receipt_state != "rejected":
                if (
                    final_status == "success"
                    and confirmed
                    and lease_guard is not None
                    and not lease_guard.lost
                ):
                    # The account-state write below is the durable business
                    # commit. The readback immediately after it is part of
                    # the confirmed receipt proof.
                    pass
                elif final_status == "deactivated":
                    # Confirmed account death is terminal. It must not be
                    # downgraded to request_unknown just because an earlier
                    # remote write also needs receipt reconciliation.
                    pass
                else:
                    final_status = "attention_required"
                    credential_state = "valid" if existing_valid else "pending_confirmation"
                    final_error = final_error or "远端 OAuth 结果待确认"
                    run_summary.update({
                        "outcome": "request_unknown",
                        "reconcile_required": True,
                        "remote_receipt_state": remote_receipt_state or "started",
                    })
            # Persist the business outcome before publishing the child Run's
            # terminal/dependency-ready state. A continuation must not race
            # the account row and conclude from a stale credential state.
            if final_status == "success":
                oauth_observer.phase = "codex_account_writeback"
            account_writeback_confirmed = db.update_account_codex_operation_state(
                email,
                credential_state=credential_state,
                execution_status="empty",
                last_run_status=final_status,
                error=final_error,
                active_run_id=0,
            )
            if final_status == "success":
                observed_writeback = bool(account_writeback_confirmed)
                oauth_observer.phase = "codex_account_readback"
            account_after = db.get_account_by_email(email) or {}
            local_readback_confirmed = (
                final_status == "success"
                and str(account_after.get("codex_credential_state") or "").lower() == "valid"
            )
            if final_status == "success":
                observed_readback = local_readback_confirmed
                oauth_observer.phase = None
            if final_status == "success" and not (
                account_writeback_confirmed and local_readback_confirmed
            ):
                final_status = "attention_required"
                credential_state = "valid" if existing_valid else "pending_confirmation"
                final_error = "Codex 凭证本地写回或 readback 未确认"
                run_summary.update({
                    "status": final_status,
                    "ok": False,
                    "outcome": "request_unknown",
                    "reconcile_required": True,
                    "remote_receipt_state": remote_receipt_state or "started",
                })
                db.update_account_codex_operation_state(
                    email,
                    credential_state=credential_state,
                    execution_status="empty",
                    last_run_status=final_status,
                    error=final_error,
                    active_run_id=0,
                )
            run_summary.update({
                "status": final_status,
                "ok": final_status == "success",
            })
            if final_status == "success":
                remote_receipt_state = "confirmed"
                operation_task_store.record_remote_receipt(
                    run_id,
                    execution_id=execution_id,
                    lease_token=lease_token,
                    outcome="confirmed",
                    action="codex_oauth",
                    request_id=f"codex-oauth:{run_id}",
                    detail={
                        "remote_result_confirmed": True,
                        "local_business_writeback_confirmed": account_writeback_confirmed,
                        "local_readback_confirmed": local_readback_confirmed,
                    },
                )
            elif final_status != "deactivated" and remote_intent_started and remote_receipt_state != "rejected":
                run_summary.setdefault("outcome", "request_unknown")
                run_summary.setdefault("reconcile_required", True)
                run_summary.setdefault("remote_receipt_state", remote_receipt_state or "started")
            if final_status == "deactivated":
                persisted = db.mark_account_deactivated(
                    account_id,
                    reason=final_error or "account_deactivated",
                    source="codex_oauth",
                )
                if not persisted:
                    logger.error("Codex OAuth 废号状态写回失败：account_id=%s run_id=%s", account_id, run_id)
            sub2api_targets = (current.get("data") or {}).get("sub2api_targets") or {}
            if final_status == "success" and sub2api_targets:
                from core.integrations.sub2api import automatic_sync, client as sub2api_client, jobs as sub2api_jobs
                from core.storage import codex as codex_store

                try:
                    token.checkpoint()
                    filename = Path(str(result.get("file_path") or "")).name
                    text, filename = codex_store.read_codex_credential(filename)
                    credential_id = sub2api_jobs.sync_credential_id(filename, json.loads(text))
                    backend = sub2api_targets.get("backend_identity") or sub2api_client.configured_backend_identity()
                    synced = automatic_sync.queue_associated_targets(
                        filename, credential_id, backend,
                        remote_account_ids=sub2api_targets.get("remote_account_ids") or [],
                        trigger="sub2api_monitor",
                    )
                    message = f"Codex 授权成功，{synced['message']}"
                except OperationCancelled:
                    synced = {"status": "cancelled", "error_code": "sub2api_sync_cancelled"}
                    message = "Codex 授权成功，已按取消请求停止后续 sub2api 同步"
                except Exception as exc:
                    oauth_observer.sync_details["exception"] = exc
                    synced = {"status": "failed", "error_code": "sub2api_sync_enqueue_failed", "error": f"同步入队失败（{type(exc).__name__}）"}
                    message = "Codex 授权成功，sub2api 同步入队未完成，巡检将继续恢复"
                result.update({"sub2api_sync": synced, "message": message})
                run_summary.update({"sub2api_sync": synced, "message": message})
                persisted = _finish_fenced(final_status, message=message, error=final_error, summary=run_summary)
                return {**result, "status": final_status, "run_id": run_id, "persisted": persisted}
            if final_status == "success" and snapshot.get("auto_upload_sub2api", False):
                from core.codex.sub2api_sync import sync_confirmed_credential

                def _assert_sync_lease() -> None:
                    if lease_guard is not None and lease_guard.lost:
                        raise task_gateway.OperationLeaseLost("sub2api 同步期间账号租约丢失")

                def _sync_checkpoint() -> None:
                    _assert_sync_lease()
                    token.checkpoint()

                report(stage="sub2api_sync", message="开始检查 Sub2API 自动同步目标", state="running")
                synced = sync_confirmed_credential(
                    result, email=email, checkpoint=_sync_checkpoint, assert_lease=_assert_sync_lease,
                    diagnostic_details=oauth_observer.sync_details,
                )
                sync_status = synced["status"]
                if sync_status == "success":
                    sync_message = "Codex 授权成功，已上传 sub2api 并启用调度"
                    sync_state = "success"
                elif sync_status in {"skipped", "pending"}:
                    sync_message = f"Codex 授权成功，{synced['message']}"
                    sync_state = sync_status
                else:
                    sync_message = f"Codex 授权成功；sub2api 自动同步未完成：{synced['error']}"
                    sync_state = "failed"
                report(
                    stage="sub2api_sync", message=sync_message,
                    state=sync_state, level="WARNING" if sync_state == "failed" else "INFO", detail=synced,
                )
                result.update({"sub2api_sync": synced, "message": sync_message})
                run_summary.update({"sub2api_sync": synced, "message": sync_message})
                persisted = _finish_fenced(
                    final_status, message=sync_message, error=final_error, summary=run_summary,
                )
                return {**result, "status": final_status, "run_id": run_id, "task_persistence_confirmed": persisted}
            _finish_fenced(final_status, message=str(result.get("message") or ""),
                           error=final_error, summary=run_summary)
            return {**result, "status": final_status, "run_id": run_id}
    except (OperationSettlementPending, OperationSettlementConflict, OperationSettlementFenced):
        raise
    except _CompletionRegistrationPending as exc:
        try:
            settlement_context.defer(reason=str(exc), delay_seconds=1.0)
            db.update_account_codex_operation_state(email, execution_status="queued", active_run_id=run_id)
            task_gateway.notify_dispatch()
            return {"status": "deferred", "ok": False, "run_id": run_id, "reason": str(exc)}
        except OperationCancelled:
            pass
        message = "任务在等待注册结束前收到取消请求"
        db.update_account_codex_operation_state(
            email, execution_status="empty", last_run_status="cancelled",
            error=message, active_run_id=0,
        )
        _finish_fenced(
            "cancelled", error=message,
            summary={"ok": False, "status": "cancelled", "message": message},
            diagnostic_control="cancelled",
        )
        return {"status": "cancelled", "ok": False, "message": message, "run_id": run_id}
    except task_gateway.OperationLeaseLost as exc:
        if preflight_open:
            report(stage="preflight", message="配置预检因租约丢失中断，结果待核验", event_type="note.warning", level="WARNING", detail={"lease_lost": True, "reconcile_required": True})
        if network_open:
            report(stage="network", message="账号 OAuth 网络线路申请因租约丢失中断，结果待核验", event_type="note.warning", level="WARNING", detail={"lease_lost": True, "reconcile_required": True})
        if browser_open:
            report(stage="browser", message="OAuth 驱动因租约丢失中断，结果待核验", event_type="note.warning", level="WARNING", detail={"lease_lost": True, "reconcile_required": True})
        message = str(exc) or "账号操作租约丢失，远端结果待核验"
        logger.error("Codex operation lease 丢失：run=%s", run_id)
        _finish_fenced(
            "attention_required",
            message="Codex OAuth 远端结果待核验，禁止自动重做",
            error=message,
            summary={
                "ok": False,
                "status": "attention_required",
                "outcome": "request_unknown",
                "reconcile_required": True,
                "lease_lost": True,
            },
            diagnostic_control="codex_oauth_lease_lost",
        )
        return {
            "status": "attention_required",
            "ok": False,
            "message": "Codex OAuth 远端结果待核验，禁止自动重做",
            "run_id": run_id,
        }
    except OperationCancelled as exc:
        if preflight_open:
            report(stage="preflight", message="配置预检已取消", event_type="note.warning", level="WARNING", detail={"cancelled": True})
        if network_open:
            report(stage="network", message="账号 OAuth 网络线路申请已取消", event_type="note.warning", level="WARNING", detail={"cancelled": True})
        if browser_open:
            report(stage="browser", message="OAuth 驱动已取消", event_type="note.warning", level="WARNING", detail={"cancelled": True})
        message = str(exc) or "用户手动停止 Codex 补跑"
        if remote_intent_started and remote_receipt_state != "rejected":
            _finish_fenced(
                "attention_required",
                message="停止请求发生在远端边界后；结果待核验",
                error=message,
                summary={
                    "ok": False,
                    "status": "attention_required",
                    "outcome": "request_unknown",
                    "reconcile_required": True,
                    "remote_receipt_state": remote_receipt_state or "started",
                },
            )
            return {
                "status": "attention_required",
                "ok": False,
                "message": "停止请求发生在远端边界后；结果待核验",
                "run_id": run_id,
            }
        db.update_account_codex_operation_state(
            email, execution_status="empty", last_run_status="cancelled",
            error=message, active_run_id=0,
        )
        _finish_fenced(
            "cancelled",
            error=message,
            summary={"ok": False, "status": "cancelled", "message": message},
            diagnostic_control="cancelled",
        )
        return {"status": "cancelled", "ok": False, "message": message, "run_id": run_id}
    except Exception as exc:
        if preflight_open:
            report(stage="preflight", message="配置预检失败", state="failed", level="ERROR", detail={"error": f"{type(exc).__name__}: {str(exc)[:180]}"})
        if network_open:
            report(stage="network", message="账号 OAuth 网络线路申请失败", state="failed", level="ERROR", detail={"error": f"{type(exc).__name__}: {str(exc)[:180]}"})
        if browser_open:
            report(stage="browser", message="OAuth 驱动执行失败", state="failed", level="ERROR", detail={"error": f"{type(exc).__name__}: {str(exc)[:180]}"})
        if oauth_observer.problem is None:
            failure_stage = "preflight" if preflight_open else "network" if network_open else None
            if getattr(exc, "diagnostic_code", None) in {
                "codex_oauth_unavailable", "codex_oauth_diagnostic_driver_invalid",
            }:
                failure_stage = "preflight"
            oauth_observer.failure(exc, stage=failure_stage)
        message = f"{type(exc).__name__}: {exc}"
        logger.exception("Codex operation 执行失败：run=%s email=%s", run_id, email)
        final_status = "attention_required" if (
            remote_intent_started and remote_receipt_state != "rejected"
        ) else "failed"
        final_summary = {
            "ok": final_status == "success",
            "status": final_status,
            "message": message,
            "execution_id": execution_id,
            "lease_owner": execution_id,
            "workspace_target": workspace_target,
        }
        failure_code = getattr(exc, "code", None)
        final_summary.update(_safe_codex_failure_details({"cause_code": failure_code}))
        if final_status == "attention_required":
            final_summary.update({
                "outcome": "request_unknown",
                "reconcile_required": True,
                "remote_receipt_state": remote_receipt_state or "started",
            })
        db.update_account_codex_operation_state(
            email, execution_status="empty", last_run_status=final_status,
            error=message, active_run_id=0,
        )
        _finish_fenced(final_status, error=message, summary=final_summary)
        return {"status": final_status, "ok": False, "message": message, "run_id": run_id}
    finally:
        try:
            from core.operations.concurrency import set_execution_state

            set_execution_state(execution, "cleaning")
        except Exception:
            logger.exception("Codex 清理状态暂未同步，许可继续保留：run_id=%s", run_id)
        if file_handler is not None:
            try:
                root_logger.removeHandler(file_handler)
                file_handler.close()
            except Exception:
                pass
        active_error = sys.exc_info()[1]
        cleanup_error = None
        try:
            if route_cleanup is not None:
                route_cleanup.release()
        except Exception as exc:
            cleanup_error = exc
        # The context retains the final guard until exact settlement confirms;
        # pending finish/defer must not delete its only original fence here.
        with _LOCAL_TOKENS_LOCK:
            _LOCAL_TOKENS.pop(run_id, None)
        _forget_dispatched(run_id)
        task_run_log.clear_current_context()
        if cleanup_error is not None and not isinstance(
            active_error, (OperationSettlementPending, OperationSettlementConflict, OperationSettlementFenced),
        ):
            raise OperationSettlementPending("Codex route cleanup pending") from cleanup_error
