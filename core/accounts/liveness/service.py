# -*- coding: utf-8 -*-
"""账号查活后台队列：协议 BrowserSession 指纹环境 + 独立日志。"""
from __future__ import annotations

import logging
import sys
import threading
import time as time
import uuid as uuid
from datetime import datetime as datetime
from pathlib import Path

from config.operation_drivers import REFRESH_AT_INTERNAL_DRIVERS, REFRESH_AT_VERSION_ALIASES
from config.schema import get_config_snapshot
from core.operations.diagnostics.adapters import accounts_health
from core.operations.runtime import OperationCancelled as OperationCancelled
from core.operations import run_log as task_run_log
from core.operations import task_gateway as account_task_store
from core.storage import accounts as db
from core.accounts.liveness import (
    native_submission, proxy_policy, refresh_receipts, settings, submission, writeback,
)
from core.accounts.liveness.durable_tasks import (
    _handle_live_operation as _handle_live_operation,
    _retry_live_check_operation as _retry_live_check_operation,
    _retry_token_refresh_operation as _retry_token_refresh_operation,
    register_actions,
    register_maintenance_operation_handlers as register_maintenance_operation_handlers,
    register_operation_handlers as register_operation_handlers,
    start_dispatcher as start_dispatcher,
    start_maintenance_dispatcher as start_maintenance_dispatcher,
)
from core.accounts.liveness.execution import run_live_check
from core.accounts.liveness.execution_auth_context import resolve_protocol_identity
from core.accounts.liveness.execution_cleanup import _finish_execution_cleanup as _finish_execution_cleanup
from core.accounts.liveness.execution_reporting import append_legacy_log
from core.accounts.liveness.ordinary_probe import _browser_live_check_probe as _browser_live_check_probe
from core.accounts.liveness.inline import (
    is_checking as is_checking,
    queue_settings as queue_settings,
    run_account_live_check_inline as run_account_live_check_inline,
)
from core.accounts.liveness.protocol.legacy import check_account_liveness as check_account_liveness, log_path as log_path
from core.accounts.liveness.refresh_execution import bind_refresh_runner
from core.accounts.liveness.refresh_receipts import _record_refresh_receipt as _record_refresh_receipt
from core.accounts.liveness.proxy_policy import (
    _token_probe_retryable as _token_probe_retryable,
    _at_network_recovery_policy as _at_network_recovery_policy,
    _is_retryable_account_proxy_acquisition_error as _is_retryable_account_proxy_acquisition_error,
)
from core.accounts.liveness.refresh_outcomes import (
    _is_proxy_transport_failure as _is_proxy_transport_failure,
    _mark_refresh_reconcile_required,
    _refresh_exception_is_unknown,
    _refresh_result_before_remote_boundary as _refresh_result_before_remote_boundary,
    _refresh_result_is_no_mail as _refresh_result_is_no_mail,
    _refresh_result_is_rejected as _refresh_result_is_rejected,
    _refresh_result_is_temporary_mailbox_failure as _refresh_result_is_temporary_mailbox_failure,
    _refresh_result_is_unknown,
    _refresh_result_not_submitted as _refresh_result_not_submitted,
    _unknown_refresh_response_observed as _unknown_refresh_response_observed,
)
from core.accounts.liveness.reporting import (
    _ReporterAdapter as _BaseReporterAdapter,
    _report_protocol_v2_refresh as _project_protocol_v2_refresh,
    _report_refresh_finished as _report_refresh_finished,
    _report_roxy_password_evidence as _report_roxy_password_evidence,
)
from core.accounts.liveness.result_projection import (
    _SAFE_AUTH_DIAGNOSTIC_OPERATIONS as _SAFE_AUTH_DIAGNOSTIC_OPERATIONS,
    _SAFE_AUTH_FAILURE_KINDS as _SAFE_AUTH_FAILURE_KINDS,
    _SAFE_REFRESH_CAUSE_CODES as _SAFE_REFRESH_CAUSE_CODES,
    _attach_auth_projection,
    _live_observation as _live_observation,
    _live_terminal_summary as _live_terminal_summary,
    _safe_refresh_auth_diagnostics,
    _safe_refresh_cause_code,
)
from core.accounts.liveness.settings import (
    _REFRESH_AT_VERSIONS_BY_INTERNAL_DRIVER as _REFRESH_AT_VERSIONS_BY_INTERNAL_DRIVER,
    _resolve_at_refresh_country as _resolve_at_refresh_country,
    _snapshot_value as _snapshot_value,
)
from core.accounts.liveness.submission import (
    LIVE_CONFIG_ALLOWLIST as LIVE_CONFIG_ALLOWLIST,
    _missing_access_token_error as _missing_access_token_error,
    _native_response as _native_response,
    _numeric_batch_id as _numeric_batch_id,
)
from core.operations.reporter import TaskReporter
from core.accounts.plans.client import check_account_plan, token_claims
from core.accounts.liveness.router import LiveCheckDriverError, resolve_driver, run_probe
from core.auth.protocol.openai_auth import detect_account_unusable_text
from core.operations.executor import (
    configured_workers as configured_workers,
    operation_log_context as operation_log_context,
)
from core.operations.executor import executor as _EXECUTOR

logger = logging.getLogger('core.live_check_service')

# 迁出的逻辑按调用读取旧入口的依赖，共享本进程的查活集合与队列许可。
_SUBMISSION_ENTRY = sys.modules[__name__]
_QUEUE_LIMIT = 500
_QUEUE_SLOTS = threading.BoundedSemaphore(_QUEUE_LIMIT)  # synchronous inline compatibility only
_RUNNING: set[int] = set()
_LOCK = threading.Lock()


def _refresh_execution_runner(driver: str):
    return bind_refresh_runner(_SUBMISSION_ENTRY, driver)


def _captured_proxy_source(purpose: str) -> str | None:
    return native_submission._captured_proxy_source(_SUBMISSION_ENTRY, purpose)


class _ReporterAdapter(_BaseReporterAdapter):
    def _new_legacy_reporter(self, task_id: int | None) -> TaskReporter:
        return TaskReporter(task_id)

    def _set_current_stage(self, stage: str, **details) -> None:
        task_run_log.set_current_stage(stage, **details)


def _report_protocol_v2_refresh(reporter: TaskReporter, result: dict) -> None:
    _project_protocol_v2_refresh(reporter, result, diagnostics_for=_safe_refresh_auth_diagnostics)


def _reporter(
    task_id: int | None,
    context=None,
    *,
    finish_operation: bool = True,
    parent_step_id: str | None = None,
):
    return _ReporterAdapter(
        task_id,
        context,
        finish_operation=finish_operation,
        parent_step_id=parent_step_id,
    )


def _checkpoint(context, message: str = "用户手动停止维护任务") -> None:
    refresh_receipts.checkpoint(_SUBMISSION_ENTRY, context, message)


def _confirm_refresh_receipt(
    *, context, boundary: dict | None, result: dict, account_id: int, writeback_ok: bool,
) -> bool:
    return writeback.confirm_refresh_receipt(
        _SUBMISSION_ENTRY, context=context, boundary=boundary, result=result, account_id=account_id,
        writeback_ok=writeback_ok,
    )


def _append_log(email: str, line: str, *, clear: bool = False) -> None:
    append_legacy_log(_SUBMISSION_ENTRY, email, line, clear=clear)


def _roxy_fallback_enabled(config_snapshot: dict | None = None) -> bool:
    return settings._roxy_fallback_enabled(_SUBMISSION_ENTRY, config_snapshot)


def _account_action_proxy_retry_limit(config_snapshot: dict | None = None) -> int:
    return proxy_policy._account_action_proxy_retry_limit(_SUBMISSION_ENTRY, config_snapshot)


def _account_action_proxy_retry_delay(config_snapshot: dict | None = None) -> float:
    return proxy_policy._account_action_proxy_retry_delay(_SUBMISSION_ENTRY, config_snapshot)


def _acquire_account_proxy_with_retries(
    *, acquire_proxy, account_id: int, email: str, purpose: str, rotation_index: int = 0,
    retry_callback=None, config_snapshot: dict | None = None, source: str | None = None,
    region: str | None = None, timeout: float | None = None,
):
    return proxy_policy.acquire_account_proxy_with_retries(
        _SUBMISSION_ENTRY, acquire_proxy=acquire_proxy, account_id=account_id, email=email,
        purpose=purpose, rotation_index=rotation_index, retry_callback=retry_callback,
        config_snapshot=config_snapshot, source=source, region=region, timeout=timeout,
    )


def _resolve_refresh_driver(requested: str | None = None, *, config_snapshot: dict | None = None) -> str:
    return settings._resolve_refresh_driver(_SUBMISSION_ENTRY, requested, config_snapshot=config_snapshot)


def _refresh_protocol_version(refresh_driver: str | None) -> str | None:
    return settings._refresh_protocol_version(_SUBMISSION_ENTRY, refresh_driver)


def _refresh_driver_request(refresh_driver: str | None) -> str | None:
    return settings._refresh_driver_request(_SUBMISSION_ENTRY, refresh_driver)


def deployment_unavailable(
    *, force_refresh: bool, driver: str | None = None, config_snapshot: dict | None = None,
) -> dict | None:
    return settings.deployment_unavailable(
        _SUBMISSION_ENTRY, force_refresh=force_refresh, driver=driver, config_snapshot=config_snapshot,
    )


def configured_refresh_unavailable(config_snapshot: dict) -> dict | None:
    return settings.configured_refresh_unavailable(_SUBMISSION_ENTRY, config_snapshot)


def _resolve_protocol_identity(account_id: int, refresh_driver: str | None, config_snapshot: dict | None = None):
    return resolve_protocol_identity(_SUBMISSION_ENTRY, account_id, refresh_driver, config_snapshot)


def _run_live_check(
    *,
    account_id: int,
    email: str,
    proxy: str | None,
    trigger: str,
    task_id: int | None = None,
    force_refresh: bool = False,
    driver: str | None = None,
    refresh_driver: str | None = None,
    release_queue_slot: bool = False,
    operation_context=None,
    finish_operation: bool = True,
    config_snapshot: dict | None = None,
    proxy_source: str | None = None,
    on_authenticated=None,
    result_writer=None,
    completion_auth: bool = False,
    parent_step_id: str | None = None,
    diagnostic_result: dict | None = None,
    reuse_session: bool | None = None,
) -> dict:
    return run_live_check(
        _SUBMISSION_ENTRY, account_id=account_id, email=email, proxy=proxy, trigger=trigger, task_id=task_id,
        force_refresh=force_refresh, driver=driver, refresh_driver=refresh_driver, release_queue_slot=release_queue_slot,
        operation_context=operation_context, finish_operation=finish_operation, config_snapshot=config_snapshot,
        proxy_source=proxy_source, on_authenticated=on_authenticated, result_writer=result_writer, completion_auth=completion_auth,
        parent_step_id=parent_step_id, diagnostic_result=diagnostic_result, reuse_session=reuse_session,
    )


def _cancel_unclaimed_native_run(run_id: int | None, reason: str) -> None:
    native_submission._cancel_unclaimed_native_run(_SUBMISSION_ENTRY, run_id, reason)


def _submit_native_live(
    *, account_id: int, email: str, trigger: str, task_type: str,
    force_refresh: bool, driver: str | None, refresh_driver: str | None,
    explicit_proxy_requested: bool, batch_id: str | None, idempotency_key: str | None,
    resource_family: str = "openai_interactive",
    allow_missing_token: bool = False,
    config_snapshot: dict | None = None,
    account_request_key: str | None = None,
) -> dict:
    return native_submission._submit_native_live(
        _SUBMISSION_ENTRY,
        account_id=account_id, email=email, trigger=trigger, task_type=task_type,
        force_refresh=force_refresh, driver=driver, refresh_driver=refresh_driver,
        explicit_proxy_requested=explicit_proxy_requested, batch_id=batch_id, idempotency_key=idempotency_key,
        resource_family=resource_family, allow_missing_token=allow_missing_token, config_snapshot=config_snapshot,
        account_request_key=account_request_key,
    )


def enqueue_account_live_check(
    *,
    account_id: int,
    email: str,
    trigger: str = "manual",
    proxy: str | None = None,
    batch_id: str | None = None,
    force_refresh: bool = False,
    driver: str | None = None,
    idempotency_key: str | None = None,
    resource_family: str = "openai_interactive",
    allow_missing_token: bool = False,
    config_snapshot: dict | None = None,
    account_request_key: str | None = None,
) -> dict:
    return native_submission.enqueue_account_live_check(
        _SUBMISSION_ENTRY,
        account_id=account_id, email=email, trigger=trigger, proxy=proxy, batch_id=batch_id,
        force_refresh=force_refresh, driver=driver, idempotency_key=idempotency_key,
        resource_family=resource_family, allow_missing_token=allow_missing_token,
        config_snapshot=config_snapshot, account_request_key=account_request_key,
    )


# Registration is side-effect free when the shared helper is not installed yet;
# once installed it makes restart recovery visible to the existing runtime
# dispatcher without creating a service-owned consumer thread.
register_actions()
