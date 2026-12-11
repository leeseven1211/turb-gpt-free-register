# -*- coding: utf-8 -*-
"""原生任务执行仓储的兼容入口；数据库写入按职责分配。"""
from __future__ import annotations

import logging
from typing import Any, Iterable
# 保留调用方替换同一模块对象的兼容入口。
from core.storage import records as record_store  # noqa: F401
from core.bulk_operations import execution as bulk_execution  # noqa: F401
from core.storage.operations.remote_checkpoint import (
    _remote_checkpoint_event as _remote_checkpoint_event,
    _remote_write_checkpoint as _remote_write_checkpoint,
    record_remote_intent as record_remote_intent,
    record_remote_receipt as record_remote_receipt,
)
from core.storage.operations.remote_checkpoint_fence import (
    _remote_checkpoint_fence as _remote_checkpoint_fence,
    fence_execution as fence_execution,
)

from core.storage.operations.runtime_dependencies import (
    register_task_dependency as register_task_dependency,
    mark_task_dependency_ready as mark_task_dependency_ready,
    list_ready_task_dependencies as list_ready_task_dependencies,
    claim_task_dependency as claim_task_dependency,
    complete_task_dependency as complete_task_dependency,
)
from core.storage.operations.runtime_dependency_results import (
    apply_task_dependency_result as apply_task_dependency_result,
)
from core.storage.operations.runtime_parents import (
    _reconcile_parent_task_cur as _reconcile_parent_task_cur,
    _reconcile_parent_task as _reconcile_parent_task,
    reconcile_parent_task as reconcile_parent_task,
    link_registration_setup_parent as link_registration_setup_parent,
)
from core.storage.operations.runtime_submission import (
    _insert_runtime_run as _insert_runtime_run,
    create_runtime_task as create_runtime_task,
)
from core.storage.operations.runtime_batch_submission import (
    create_runtime_batch as create_runtime_batch,
    create_runtime_tasks_many as create_runtime_tasks_many,
    refresh_runtime_batches as refresh_runtime_batches,
    mark_runtime_batch_empty as mark_runtime_batch_empty,
    set_runtime_batch_skipped as set_runtime_batch_skipped,
)
from core.storage.operations.runtime_retry import (
    retry_runtime_task as retry_runtime_task,
)
from core.storage.operations.runtime_dispatch import (
    get_run as get_run,
    active_run_for_account as active_run_for_account,
    list_queued_runs as list_queued_runs,
    list_dispatchable_runs as list_dispatchable_runs,
    claim_next_queued_run as claim_next_queued_run,
)
from core.storage.operations.runtime_claim import (
    claim_run as claim_run,
    requeue_claimed_run as requeue_claimed_run,
)
from core.storage.operations.runtime_progress import (
    append_runtime_event as append_runtime_event,
    mark_run_settling as mark_run_settling,
    _resource_change as _resource_change,
    register_resource as register_resource,
    release_resource as release_resource,
    confirm_grizzly_sms_cancellation as confirm_grizzly_sms_cancellation,
)
from core.storage.operations.runtime_leases import (
    heartbeat_run as heartbeat_run,
    _acquire_account_lease as _acquire_account_lease,
    release_account_lease as release_account_lease,
    acquire_account_lease as acquire_account_lease,
)
from core.storage.operations.runtime_cancellation import (
    request_run_cancel as request_run_cancel,
    terminate_run as terminate_run,
    is_run_cancel_requested as is_run_cancel_requested,
)
from core.storage.operations.runtime_terminal_evidence import (
    _finish_deactivated_before_execution as _finish_deactivated_before_execution,
    _confirmed_plan_refresh as _confirmed_plan_refresh,
    _confirmed_account_setup_partial as _confirmed_account_setup_partial,
    _password_change_pending_closeout as _password_change_pending_closeout,
)
from core.storage.operations.runtime_terminal import (
    finish_run as finish_run,
)


logger = logging.getLogger('core.storage.operation')


def has_active_runtime_operations(
    *,
    task_types: Iterable[str] | None = None,
    source_systems: Iterable[str] | None = None,
) -> bool:
    from core.storage.operations import recovery

    return recovery.has_active_runtime_operations(task_types=task_types, source_systems=source_systems)

def list_active_runtime_recovery_exclusions(
    *,
    task_types: Iterable[str] | None = None,
    source_systems: Iterable[str] | None = None,
) -> dict[str, Any]:
    from core.storage.operations import recovery

    return recovery.list_active_runtime_recovery_exclusions(task_types=task_types, source_systems=source_systems)

def list_interrupted_runtime_runs(
    *, task_type: str | None = None,
    recovery_reason: str | None = None,
    limit: int = 500,
) -> list[dict]:
    from core.storage.operations import recovery

    return recovery.list_interrupted_runtime_runs(task_type=task_type, recovery_reason=recovery_reason, limit=limit)

def list_reconciliation_accounts(
    *,
    task_type: str,
    account_ids: Iterable[int] | None = None,
    source_systems: Iterable[str] | None = ("native_operations",),
    limit: int = 5000,
) -> list[dict]:
    from core.storage.operations import recovery

    return recovery.list_reconciliation_accounts(task_type=task_type, account_ids=account_ids, source_systems=source_systems, limit=limit)

def mark_runtime_run_projection_reconciled(run_id: int, *, repaired_count: int = 0) -> bool:
    from core.storage.operations import recovery

    return recovery.mark_runtime_run_projection_reconciled(run_id, repaired_count=repaired_count)

def recover_interrupted_runtime_runs(*, stale_after_seconds: int = 15 * 60) -> int:
    from core.storage.operations import recovery

    return recovery.recover_interrupted_runtime_runs(stale_after_seconds=stale_after_seconds)

def recover_stale_task_dependencies(*, stale_after_seconds: int = 15 * 60) -> int:
    from core.storage.operations import recovery

    return recovery.recover_stale_task_dependencies(stale_after_seconds=stale_after_seconds)

def projection_worker_status() -> dict[str, object]:
    from core.storage.operations import projection

    return projection.projection_worker_status()

def get_task(task_id: int, *, include_events: bool = True) -> dict | None:
    from core.storage.operations import store

    return store.get_task(task_id, include_events=include_events)

__all__ = [
    "acquire_account_lease",
    "active_run_for_account",
    "append_runtime_event",
    "apply_task_dependency_result",
    "claim_next_queued_run",
    "claim_run",
    "claim_task_dependency",
    "complete_task_dependency",
    "create_runtime_batch",
    "create_runtime_task",
    "create_runtime_tasks_many",
    "fence_execution",
    "finish_run",
    "get_run",
    "get_task",
    "has_active_runtime_operations",
    "heartbeat_run",
    "is_run_cancel_requested",
    "list_active_runtime_recovery_exclusions",
    "list_dispatchable_runs",
    "list_interrupted_runtime_runs",
    "list_queued_runs",
    "list_ready_task_dependencies",
    "list_reconciliation_accounts",
    "mark_run_settling",
    "mark_runtime_batch_empty",
    "mark_runtime_run_projection_reconciled",
    "mark_task_dependency_ready",
    "projection_worker_status",
    "reconcile_parent_task",
    "record_remote_intent",
    "record_remote_receipt",
    "recover_interrupted_runtime_runs",
    "recover_stale_task_dependencies",
    "refresh_runtime_batches",
    "register_resource",
    "register_task_dependency",
    "release_account_lease",
    "release_resource",
    "request_run_cancel",
    "requeue_claimed_run",
    "retry_runtime_task",
    "set_runtime_batch_skipped",
    "terminate_run",
]
