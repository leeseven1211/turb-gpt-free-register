# -*- coding: utf-8 -*-
"""WebUI request context and explicit process lifecycle."""
from __future__ import annotations

import logging
import atexit
import os
import threading
import time
from typing import Any

from core import db as db
from core.codex import (
    operation_service as codex_operation_service,
    retry_service as codex_retry_service,  # noqa: F401
    token_refresh_service as codex_token_refresh_service,  # noqa: F401
)
from core.accounts import (
    completion_dependencies as completion_dependencies,
    completion_execution as completion_execution,
    operation_results as operation_results,
    operation_handlers,
    operation_settings,
    setup_execution as setup_execution,
)
from core.accounts.operation_coordinator import COMPLETION_RESOURCE_FAMILY, RUNTIME_SOURCE_SYSTEM
from core.accounts.deactivation import mail_scan as deactivation_mail_service  # noqa: F401
from core.accounts.liveness import service as live_check_service  # noqa: F401
from core import operation_task_store
from core.accounts.plans import service as plan_check_service  # noqa: F401
from core.sms import provider as sms_provider
from core.operations import action_service as action_service, reconciliation, task_gateway as task_gateway
from core.operations import task_gateway as account_task_store
from core.operations.executor import executor as _ACCOUNT_EXECUTOR

from webui.runtime_account_operations import (
    _runtime_config_snapshot as _runtime_config_snapshot,
    _legacy_runtime_snapshot as _legacy_runtime_snapshot,
    _completion_settings_from_snapshot as _completion_settings_from_snapshot,
    _runtime_submission_snapshot as _runtime_submission_snapshot,
    _runtime_execution_settings as _runtime_execution_settings,
    _account_setup_readback as _account_setup_readback,
    _account_setup_receipt as _account_setup_receipt,
    _submit_native_account_setup_child as _submit_native_account_setup_child,
    _safe_operation_result as _safe_operation_result,
    _NativeTaskLifecycle as _NativeTaskLifecycle,
    _run_account_completion_worker as _run_account_completion_worker,
    _native_task_data as _native_task_data,
    _finish_native_context as _finish_native_context,
    _handle_native_account_setup as _handle_native_account_setup,
    _handle_native_account_completion as _handle_native_account_completion,
    _handle_native_registration_resume as _handle_native_registration_resume,
    _completion_deployment_unavailable as _completion_deployment_unavailable,
    _retry_native_runtime_task as _retry_native_runtime_task,
    _cancel_native_runtime_task as _cancel_native_runtime_task,
    _register_runtime_handlers as _register_runtime_handlers,
    _legacy_recovery_exclusions as _legacy_recovery_exclusions,
    _legacy_recovery_allowed as _legacy_recovery_allowed,
    _handle_ready_completion_dependency as _handle_ready_completion_dependency,
    _submit_ready_completion_dependency as _submit_ready_completion_dependency,
)
from webui.runtime_context import WebUIContext as WebUIContext

logger = logging.getLogger(__name__)

_RUNTIME_SOURCE_SYSTEM = RUNTIME_SOURCE_SYSTEM
_COMPLETION_RESOURCE_FAMILY = COMPLETION_RESOURCE_FAMILY

# 兼容既有调用方；执行字段白名单仅由账号核心模块维护。
_RUNTIME_CONFIG_ALLOWLIST = operation_settings.RUNTIME_CONFIG_ALLOWLIST
_RUNTIME_HANDLER_TYPES = operation_handlers.RUNTIME_HANDLER_TYPES
_LEGACY_DURABLE_TASK_TYPES = reconciliation.LEGACY_DURABLE_TASK_TYPES


_runtime_lock = threading.Lock()
_runtime_started = False
_runtime_started_at: float | None = None
_legacy_settlement_started = False
_legacy_settlement_atexit_registered = False


def _stop_legacy_settlement_if_idle(timeout: float = 1.0) -> bool:
    """Join only our idle carrier; this is not a legacy worker shutdown."""
    global _legacy_settlement_started
    from core.operations import settlement
    if not _legacy_settlement_started:
        return True
    # This compatibility entrypoint has no unified legacy producer stop proof.
    # Do not stop compensation while any legacy producer can create more work.
    with _runtime_lock:
        if _runtime_started:
            return False
    if settlement.active_counts().get("registered"):
        return False
    if any(int(value or 0) for key, value in _ACCOUNT_EXECUTOR.runtime_status().items()
           if key in {"active", "accepted"}):
        return False
    deadline = time.monotonic() + max(0.0, float(timeout))
    if not settlement.drain_runtime(deadline) or not settlement.stop_runtime(deadline):
        return False
    _legacy_settlement_started = False
    return True


def _legacy_settlement_atexit() -> None:
    if not _stop_legacy_settlement_if_idle(timeout=1.0):
        logger.warning("legacy_settlement_stop_incomplete")


def _start_legacy_settlement() -> None:
    global _legacy_settlement_started, _legacy_settlement_atexit_registered
    from core.operations import settlement
    from core.runtime.execution_access import component_start_allowed
    if not component_start_allowed():
        return
    if settlement.start_runtime():
        _legacy_settlement_started = True
    if _legacy_settlement_started and not _legacy_settlement_atexit_registered:
        atexit.register(_legacy_settlement_atexit)
        _legacy_settlement_atexit_registered = True


def runtime_status() -> dict[str, Any]:
    """Read-only process runtime state for the release agent's health route.

    The structure intentionally contains no account, token, proxy or database
    payload.  ``ready`` means WebUI startup completed; component liveness is
    exposed separately so a health route can choose strict or degraded policy.
    """
    from core.runtime.process import get_runtime_context
    from core.operations import settlement
    if get_runtime_context() is not None:
        from core.runtime.process import runtime_status as managed_status
        return managed_status()
    with _runtime_lock:
        started = bool(_runtime_started)
        started_at = _runtime_started_at
    try:
        executor_status = _ACCOUNT_EXECUTOR.status()
    except Exception as exc:
        executor_status = {"error": type(exc).__name__}
    try:
        dispatcher_status = codex_operation_service.dispatcher_status()
    except Exception as exc:
        dispatcher_status = {"error": type(exc).__name__}
    try:
        dependency_dispatcher_status = account_task_store.dependency_dispatcher_status()
    except Exception as exc:
        dependency_dispatcher_status = {"error": type(exc).__name__}
    try:
        projection_status = operation_task_store.projection_worker_status()
    except Exception as exc:
        projection_status = {"error": type(exc).__name__}
    try:
        from core.email.email_butler import usage_reports as email_usage_reports
        usage_reports_status = email_usage_reports.worker_status()
    except Exception as exc:
        usage_reports_status = {"error": type(exc).__name__}
    try:
        from core.email.email_butler import service_facts
        service_sync_status = service_facts.worker_status()
    except Exception as exc:
        service_sync_status = {"error": type(exc).__name__}
    try:
        from core.bulk_operations import service as bulk_service
        bulk_status = bulk_service.worker_status()
    except Exception as exc:
        bulk_status = {"error": type(exc).__name__}
    return {
        "ready": started,
        "started": started,
        "pid": os.getpid(),
        "started_at": started_at,
        "executor": executor_status,
        "codex_dispatcher": dispatcher_status,
        "dependency_dispatcher": dependency_dispatcher_status,
        "projection_worker": projection_status,
        "email_usage_reports": usage_reports_status,
        "email_service_sync": service_sync_status,
        "bulk_operations": bulk_status,
        "settlement": settlement.runtime_status(),
    }


def start_runtime(runtime_logger: logging.Logger | None = None) -> bool:
    """Start WebUI recovery and periodic workers once per process."""
    from core.runtime.process import get_runtime_context
    if get_runtime_context() is not None:
        from core.runtime.process import start_runtime as managed_start
        return managed_start(runtime_logger)
    global _runtime_started, _runtime_started_at
    active_logger = runtime_logger or logger
    with _runtime_lock:
        if _runtime_started:
            return False

        operation_task_store.init()
        from core.storage import c2a as c2a_storage
        from core.storage.operations import bulk
        from core.sales import store as sales_store
        bulk.init()
        c2a_storage.init()
        sales_store.init()
        _start_legacy_settlement()
        reconciliation.recover_before_handlers(active_logger)
        _register_runtime_handlers()
        from core.maintenance import sentinel
        from core.integrations.sub2api import monitor as sub2api_monitor
        from core.integrations.sub2api import manual_upload
        from core.integrations.c2a import manual_sync as c2a_manual_sync, monitor as c2a_monitor
        from core.sales.runtime import register_handler as register_sales_handler, start_periodic_sync as start_sales_sync

        sentinel.register_handler()
        sub2api_monitor.register_handler()
        manual_upload.register_handler()
        c2a_manual_sync.register_handler()
        c2a_monitor.register_handler()
        register_sales_handler()
        reconciliation.recover_before_dispatchers(active_logger)
        operation_task_store.start_projection_worker()
        from core.registration import service as registration_service

        registration_service.start_dispatcher()
        account_task_store.start_dispatcher()
        account_task_store.set_dependency_ready_handler(_submit_ready_completion_dependency)
        account_task_store.start_dependency_dispatcher()
        from core.bulk_operations import service as bulk_service
        bulk_service.start_workers()
        reconciliation.recover_ready_dependencies(active_logger)
        reconciliation.recover_local_artifacts(active_logger)
        sms_provider.start_cancel_worker()
        reconciliation.recover_account_background_state(active_logger)
        from core.accounts.deactivation.mail_scan import start_periodic_scanner
        from core.accounts.token_refresh import start_periodic_refresher
        from core.codex.token_refresh_service import start_periodic_refresher as start_codex_token_refresher

        start_periodic_scanner()
        start_periodic_refresher()
        start_codex_token_refresher()
        from core.integrations.sub2api.jobs import start_periodic_sync
        from core.integrations.sub2api.monitor import start_periodic_monitor

        start_periodic_sync()
        start_periodic_monitor()
        c2a_monitor.start_periodic_monitor()
        start_sales_sync()
        from core.accounts.auth_context_cleanup import start_periodic_cleanup
        from core.operations.retention import start_periodic_cleanup as start_task_center_retention

        start_periodic_cleanup()
        start_task_center_retention()
        try:
            from core.email.email_butler import usage_reports as email_usage_reports
            email_usage_reports.start_worker()
        except Exception as exc:
            active_logger.warning("HME 结果后台队列暂不可用 (%s)", type(exc).__name__)
        try:
            from core.email.email_butler import service_facts
            service_facts.start_worker()
        except Exception as exc:
            active_logger.warning("邮箱服务事实同步队列暂不可用 (%s)", type(exc).__name__)
        _runtime_started = True
        _runtime_started_at = time.time()
        return True


def stop_runtime(timeout: float = 60.0) -> bool:
    """Stop an explicitly installed managed runtime with truthful drain status."""
    from core.runtime.process import get_runtime_context
    if get_runtime_context() is None:
        if _runtime_started:
            from core.integrations.c2a import monitor as c2a_monitor

            c2a_monitor.stop_periodic_monitor(timeout=min(1.0, max(0.0, timeout)))
            from core.sales.runtime import stop_periodic_sync as stop_sales_sync
            stop_sales_sync(timeout=min(1.0, max(0.0, timeout)))
        # Idle failed startup may relinquish only the carrier this entrypoint
        # created. Other legacy components have no proven shutdown here.
        _stop_legacy_settlement_if_idle(timeout=min(1.0, max(0.0, timeout)))
        return False
    from core.runtime.process import stop_runtime as managed_stop
    return managed_stop(timeout=timeout)
