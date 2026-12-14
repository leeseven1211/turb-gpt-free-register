"""统一任务仓储的现有导入入口。"""
from __future__ import annotations

from typing import Any, Iterable, Mapping
from core.storage import postgres as postgres_store
from core.storage.operations import common as _common, schema as _schema
from core.storage.operations import projection as _projection, runtime as _runtime, recovery as _recovery
from core.storage.operations.history import cleanup_terminal_history
from core.operations import run_log as task_run_log
from core.bulk_operations import execution as bulk_execution

from core.storage.operations.store_compatibility_writes import (
    submit_intent as submit_intent,
    read_receipt as read_receipt,
    pending_cleanup as pending_cleanup,
    run_cleanup_once as run_cleanup_once,
    cleanup_blocks_permit as cleanup_blocks_permit,
    mark_task_dependency_ready as mark_task_dependency_ready,
    requeue_claimed_run as requeue_claimed_run,
    _remote_checkpoint_fence as _remote_checkpoint_fence,
    finish_run as finish_run,
)
from core.storage.operations.task_reads_common import (
    _task_read_connection as _task_read_connection,
)
from core.storage.operations.task_read_filters import (
    _UNCONFIRMED_RESULT_STATUS_SQL as _UNCONFIRMED_RESULT_STATUS_SQL,
    _diagnostic_label_codes as _diagnostic_label_codes,
    _operation_task_where as _operation_task_where,
    _operation_facet_label as _operation_facet_label,
)
from core.storage.operations.task_read_run_selection import (
    _TASK_LIST_RUN_FIELDS as _TASK_LIST_RUN_FIELDS,
    _operation_task_run_columns_sql as _operation_task_run_columns_sql,
    _operation_task_indexed_run_join_sql as _operation_task_indexed_run_join_sql,
    _operation_task_running_candidates_cte_sql as _operation_task_running_candidates_cte_sql,
    _operation_task_current_run_relation_sql as _operation_task_current_run_relation_sql,
    _operation_task_current_run_join_sql as _operation_task_current_run_join_sql,
    _operation_task_query_base as _operation_task_query_base,
)
from core.storage.operations.task_read_facets import (
    _OPERATION_FACET_CACHE as _OPERATION_FACET_CACHE,
    _OPERATION_FACET_CACHE_LOCK as _OPERATION_FACET_CACHE_LOCK,
    _OPERATION_FACET_CACHE_MAX as _OPERATION_FACET_CACHE_MAX,
    _OPERATION_FACET_CACHE_TTL as _OPERATION_FACET_CACHE_TTL,
    _USE_OPERATION_FACET_CACHE as _USE_OPERATION_FACET_CACHE,
    operation_facet_cache_scope as operation_facet_cache_scope,
    clear_facet_cache as clear_facet_cache,
    _operation_facets_watermark as _operation_facets_watermark,
)
from core.storage.operations.task_read_page import (
    _attach_plan_failure_summaries as _attach_plan_failure_summaries,
)
from core.storage.operations.task_listing import (
    list_tasks as list_tasks,
)
from core.storage.operations.task_details import (
    list_batches as list_batches,
    get_task_types as get_task_types,
    get_run_task_links as get_run_task_links,
    get_task as get_task,
    get_action_tasks_many as get_action_tasks_many,
    get_managed_retry_targets as get_managed_retry_targets,
    find_task_by_source as find_task_by_source,
    find_account_request_receipts as find_account_request_receipts,
)
from core.storage.operations.run_progress_reads import (
    _PROGRESS_SNAPSHOT_CACHE as _PROGRESS_SNAPSHOT_CACHE,
    _PROGRESS_SNAPSHOT_CACHE_LOCK as _PROGRESS_SNAPSHOT_CACHE_LOCK,
    _PROGRESS_SNAPSHOT_CACHE_MAX as _PROGRESS_SNAPSHOT_CACHE_MAX,
    _PROGRESS_SNAPSHOT_CACHE_TTL as _PROGRESS_SNAPSHOT_CACHE_TTL,
    get_run_progress as get_run_progress,
    _progress_cache_key as _progress_cache_key,
    clear_progress_snapshot_cache as clear_progress_snapshot_cache,
    get_registration_progress as get_registration_progress,
)
from core.storage.operations.run_history_reads import (
    list_task_events as list_task_events,
    _read_log_run as _read_log_run,
    _log_annotator as _log_annotator,
    read_task_run_log as read_task_run_log,
    export_task_run_log as export_task_run_log,
)

from core.storage.operations.common import (
    _IDENTIFIER_RE as _IDENTIFIER_RE,
    _SCHEMA_ENV as _SCHEMA_ENV,
    _TERMINAL_STATUSES as _TERMINAL_STATUSES,
    _ACTIVE_RUN_STATUSES as _ACTIVE_RUN_STATUSES,
    _ACTIVE_RUN_STATUS_SQL as _ACTIVE_RUN_STATUS_SQL,
    _TERMINAL_STATUS_SQL as _TERMINAL_STATUS_SQL,
    _REGISTRATION_CHECKPOINTS as _REGISTRATION_CHECKPOINTS,
    _LEGACY_REGISTRATION_CHECKPOINT_MAP as _LEGACY_REGISTRATION_CHECKPOINT_MAP,
    _SECRET_PARTS as _SECRET_PARTS,
    _JWT_RE as _JWT_RE,
    _PROXY_RE as _PROXY_RE,
)

_schema_name = _common._schema_name
_quote = _common._quote
_table = _common._table
_connect = _common._connect
_now = _common._now
_legacy_timestamp = _common._legacy_timestamp
_legacy_account_timestamp = _common._legacy_account_timestamp
_legacy_registration_timestamp = _common._legacy_registration_timestamp
_uuid = _common._uuid
_text = _common._text
_scrub = _common._scrub
_json = _common._json
_decode = _common._decode
_row = _common._row
_task_is_user_deleted = _common._task_is_user_deleted
_legacy_event_type_for_read = _common._legacy_event_type_for_read
_read_event = _common._read_event
_annotate_stage = _common._annotate_stage
_registration_progress_occurrence = _common._registration_progress_occurrence
_normalize_compatibility_event = _common._normalize_compatibility_event
_event_time_sort_key = _common._event_time_sort_key
_account_extra = _common._account_extra
_account_state = _common._account_state
_account_is_deactivated = _common._account_is_deactivated
_error_fields = _common._error_fields
_status = _common._status
_select_current_run = _common._select_current_run
_normalize_compatibility_run = _common._normalize_compatibility_run
_normalize_legacy_registration_progress_steps = _common._normalize_legacy_registration_progress_steps
_apply_current_run_projection = _common._apply_current_run_projection
_duration = _common._duration
_attach_admission_wait = _common._attach_admission_wait
reset_ready = _schema.reset_operation_ready
init = _schema.init_operation_schema
_run_projection_write_with_retry = _projection._run_projection_write_with_retry
_upsert_batch = _projection._upsert_batch
_upsert_attempt = _projection._upsert_attempt
_registration_task_type = _projection._registration_task_type
_next_registration_actions = _projection._next_registration_actions
_lookup_task = _projection._lookup_task
_registration_run_cause_summary = _projection._registration_run_cause_summary
_upsert_registration_job = _projection._upsert_registration_job
_upsert_account_batch = _projection._upsert_account_batch
_upsert_account_task = _projection._upsert_account_task
_upsert_account_event = _projection._upsert_account_event
_lock_projection_batch = _projection._lock_projection_batch
_effective_batch_status_counts = _projection._effective_batch_status_counts
_lock_existing_projection_queue = _projection._lock_existing_projection_queue
_refresh_batch = _projection._refresh_batch
_refresh_batches = _projection._refresh_batches
_projection_backoff = _projection._projection_backoff
_enqueue_batch_projection_cur = _projection._enqueue_batch_projection_cur
enqueue_batch_projection = _projection.enqueue_batch_projection
_claim_projection_cur = _projection._claim_projection_cur
claim_projection = _projection.claim_projection
_complete_projection = _projection._complete_projection
_fail_projection = _projection._fail_projection
_compat_registration_event_detail = _projection._compat_registration_event_detail
_project_registration_fact_events = _projection._project_registration_fact_events
_repair_terminal_task_projection = _projection._repair_terminal_task_projection
_project_claimed_batch = _projection._project_claimed_batch
run_projection_once = _projection.run_projection_once
drain_projection_queue = _projection.drain_projection_queue
_projection_worker_loop = _projection._projection_worker_loop
start_projection_worker = _projection.start_projection_worker
stop_projection_worker = _projection.stop_projection_worker
projection_worker_status = _projection.projection_worker_status
reconcile_all = _projection.reconcile_all
repair_stale_compatibility_projections = _projection.repair_stale_compatibility_projections
_correct_registration_failure_projection = _projection._correct_registration_failure_projection
sync_registration_job = _projection.sync_registration_job
refresh_registration_diagnostic = _projection.refresh_registration_diagnostic
mark_registration_jobs_deleted = _projection.mark_registration_jobs_deleted
verify = _projection.verify
_finish_deactivated_before_execution = _runtime._finish_deactivated_before_execution
register_task_dependency = _runtime.register_task_dependency
list_ready_task_dependencies = _runtime.list_ready_task_dependencies
claim_task_dependency = _runtime.claim_task_dependency
complete_task_dependency = _runtime.complete_task_dependency
apply_task_dependency_result = _runtime.apply_task_dependency_result
_reconcile_parent_task_cur = _runtime._reconcile_parent_task_cur
reconcile_parent_task = _runtime._reconcile_parent_task
create_runtime_batch = _runtime.create_runtime_batch
_insert_runtime_run = _runtime._insert_runtime_run
create_runtime_task = _runtime.create_runtime_task
create_runtime_tasks_many = _runtime.create_runtime_tasks_many
_remote_write_checkpoint = _runtime._remote_write_checkpoint
retry_runtime_task = _runtime.retry_runtime_task
get_run = _runtime.get_run
active_run_for_account = _runtime.active_run_for_account
list_queued_runs = _runtime.list_queued_runs
list_dispatchable_runs = _runtime.list_dispatchable_runs
claim_next_queued_run = _runtime.claim_next_queued_run
refresh_runtime_batches = _runtime.refresh_runtime_batches
mark_runtime_batch_empty = _runtime.mark_runtime_batch_empty
set_runtime_batch_skipped = _runtime.set_runtime_batch_skipped
claim_run = _runtime.claim_run
append_runtime_event = _runtime.append_runtime_event
fence_execution = _runtime.fence_execution
_remote_checkpoint_event = _runtime._remote_checkpoint_event
record_remote_intent = _runtime.record_remote_intent
record_remote_receipt = _runtime.record_remote_receipt
heartbeat_run = _runtime.heartbeat_run
release_account_lease = _runtime.release_account_lease
request_run_cancel = _runtime.request_run_cancel
terminate_run = _runtime.terminate_run
is_run_cancel_requested = _runtime.is_run_cancel_requested
mark_run_settling = _runtime.mark_run_settling
register_resource = _runtime.register_resource
release_resource = _runtime.release_resource
confirm_grizzly_sms_cancellation = _runtime.confirm_grizzly_sms_cancellation
_confirmed_plan_refresh = _runtime._confirmed_plan_refresh
_confirmed_account_setup_partial = _runtime._confirmed_account_setup_partial
link_registration_setup_parent = _runtime.link_registration_setup_parent
recover_stale_task_dependencies = _recovery.recover_stale_task_dependencies
list_interrupted_runtime_runs = _recovery.list_interrupted_runtime_runs
mark_runtime_run_projection_reconciled = _recovery.mark_runtime_run_projection_reconciled
has_active_runtime_operations = _recovery.has_active_runtime_operations
list_active_runtime_recovery_exclusions = _recovery.list_active_runtime_recovery_exclusions
list_reconciliation_accounts = _recovery.list_reconciliation_accounts
recover_interrupted_runtime_runs = _recovery.recover_interrupted_runtime_runs


def acquire_account_lease(
    *, account_id: int, run_id: int, resource_family: str = "openai_interactive", ttl_seconds: int = 600,
) -> str | None:
    """在调用时解析历史替换点，公开入口不再导出私有实现对象。"""
    return _runtime._acquire_account_lease(account_id=account_id, run_id=run_id,
        resource_family=resource_family, ttl_seconds=ttl_seconds)


def sync_account_task(task_id: int, *, diagnostic: Mapping | None = None) -> None:
    """调用时解析投影入口，由投影事务保存任务和诊断。"""
    return _projection.sync_account_task(task_id, diagnostic=diagnostic)


def delete_tasks_many(task_ids: Iterable[int]) -> dict[str, Any]:
    from core.storage.operations import bulk_facts

    return bulk_facts.delete_tasks_many(task_ids)


def delete_tasks(task_ids: Iterable[int]) -> dict[str, Any]:
    """兼容单条和历史调用方。"""
    return delete_tasks_many(task_ids)


def cancel_pending_jobs_many(job_ids: Iterable[int] | None = None, *, batch_id: str | None = None) -> int:
    from core.storage.operations import bulk_facts

    return bulk_facts.cancel_pending_jobs_many(job_ids, batch_id=batch_id)


def delete_registration_jobs_many(job_ids: list[int]) -> tuple[list[dict], list[dict]]:
    from core.storage.operations import bulk_facts

    return bulk_facts.delete_registration_jobs_many(job_ids)


def _compatibility_run_status_sql(
    *, run_alias: str = "rr", registration_alias: str = "registration_job",
    account_alias: str = "account_task",
) -> str:
    return _common._compatibility_run_status_sql(run_alias=run_alias, registration_alias=registration_alias, account_alias=account_alias)


def _compatibility_run_projection_sql(
    *, run_alias: str = "rr", registration_alias: str = "registration_job",
    account_alias: str = "account_task",
) -> str:
    return _common._compatibility_run_projection_sql(run_alias=run_alias, registration_alias=registration_alias, account_alias=account_alias)


def _compatibility_run_joins_sql(*, run_alias: str = "rr") -> str:
    return _common._compatibility_run_joins_sql(run_alias=run_alias)


def _registration_completion_overlay_sql(run_alias: str, registration_alias: str) -> str:
    return _common._registration_completion_overlay_sql(run_alias, registration_alias)
