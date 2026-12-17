# -*- coding: utf-8 -*-
"""Codex OAuth 唯一调度入口。

Web、注册恢复、批量操作和 CLI 都只创建 operation task/run；执行阶段通过数据库
认领、账号租约和取消令牌协调，不再向 Python 线程异步注入异常。
"""
from __future__ import annotations

import logging
import threading
from collections.abc import Callable, Mapping
from typing import Any, Iterable

from core.codex import operation_submission
from core.codex.operation_dispatch_run import execute_run, execute_with_storage_scope
from core.codex.operation_execution import (
    _CompletionRegistrationPending as _CompletionRegistrationPending,
    execute_claimed_run,
)
from core.codex.operation_log import _append_log as _append_log, log_path as log_path
from core.codex.operation_submission import (
    _duplicate_result as _duplicate_result,
    session_diagnostic_target_supported as session_diagnostic_target_supported,
)
from core.codex.operation_snapshot import (
    _legacy_config_snapshot,
    _project_config_snapshot,
    _schema_config_snapshot,
    _snapshot_payload,
)
from core.codex.operation_control import (
    _LOCAL_TOKENS as _LOCAL_TOKENS,
    _LOCAL_TOKENS_LOCK as _LOCAL_TOKENS_LOCK,
    is_retrying as is_retrying,
    request_cancel as request_cancel,
    terminate as terminate,
)
from core.codex.operation_diagnostics import (
    _is_confirmed_account_deactivation as _is_confirmed_account_deactivation,
    _safe_codex_failure_details as _safe_codex_failure_details,
    classify_codex_operation_result as classify_codex_operation_result,
)
from core.codex.route_cleanup import _RouteCleanup as _RouteCleanup
from core.storage import accounts as db
# 保留调用方使用的仓储模块对象。
from core.storage.operations import runtime as operation_task_store  # noqa: F401
from core.operations import run_log as task_run_log  # noqa: F401
from core.operations import task_gateway
from core.operations.runtime import CancellationToken, OperationCancelled as OperationCancelled
from core.operations.executor import configured_workers as configured_workers
from core.operations.executor import executor as _EXECUTOR

logger = logging.getLogger('core.codex_operation_service')

_DISPATCHED_RUNS: set[int] = set()
_DISPATCH_LOCK = threading.RLock()
_CONFIG_SNAPSHOT_PROVIDER: Callable[..., Any] | None = None
_CONFIG_PROVIDER_LOCK = threading.RLock()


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
    selected_credential_target: Mapping[str, Any] | None = None,
    config_snapshot: Mapping[str, Any] | None = None,
    source_job_id: int | None = None,
) -> dict:
    """提交一个 Codex OAuth 逻辑任务和第一次 Run。"""
    return operation_submission.submit(
        email, trigger=trigger, parent_task_id=parent_task_id, batch_id=batch_id,
        batch_ordinal=batch_ordinal, dispatch=dispatch, driver=driver, idempotency_key=idempotency_key,
        completion_auth=completion_auth, sub2api_targets=sub2api_targets, config_snapshot=config_snapshot,
        source_job_id=source_job_id, load_snapshot=_config_snapshot, deployment_unavailable=_deployment_unavailable,
        feature_ready=_feature_ready, notify_run=_dispatch,
        **({"selected_credential_target": selected_credential_target} if selected_credential_target is not None else {}),
    )


def enqueue_oauth(
    account_id: int,
    *,
    trigger: str = "sub2api_monitor",
    remote_account_ids: list[int] | None = None,
    backend_identity: str | None = None,
    selected_credential_target: Mapping[str, Any] | None = None,
) -> dict:
    """异常巡检复用既有 OAuth，保留原远端同步目标及已确认的凭据身份。"""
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
        **({"selected_credential_target": selected_credential_target} if selected_credential_target is not None else {}),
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


def retry_task(
    task_id: int,
    *,
    trigger: str = "manual_retry",
    driver: str | None = None,
    diagnostic_after_mfa: bool = False,
) -> dict:
    return operation_submission.retry_task(
        task_id, trigger=trigger, driver=driver, diagnostic_after_mfa=diagnostic_after_mfa,
        load_snapshot=_config_snapshot, deployment_unavailable=_deployment_unavailable,
        feature_ready=_feature_ready, notify_run=_dispatch,
    )


def resume_queued(*, limit: int | None = None) -> int:
    """启动 durable dispatcher and seed the queue without a 500-row ceiling."""
    start_dispatcher()
    submitted = _dispatch_queued_once(scan_limit=limit)
    task_gateway.notify_dispatch()
    return submitted


def _execute_run(run_id: int) -> dict:
    return execute_run(run_id, _execute_claimed_run)


def _execute_claimed_run(run_id: int, execution) -> dict:
    return execute_with_storage_scope(run_id, execution, _execute_claimed_run_with_context)


def _execute_claimed_run_with_context(run_id: int, execution, settlement_context) -> dict:
    return execute_claimed_run(
        run_id, execution, settlement_context,
        new_token=CancellationToken, forget_dispatched=_forget_dispatched,
        load_snapshot=_config_snapshot, deployment_unavailable=_deployment_unavailable, feature_ready=_feature_ready,
    )
