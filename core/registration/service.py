"""
注册任务服务层：
    - PostgreSQL 保存排队任务，获准后才执行 run_registration
    - 所有入口共用部署、驱动和批次许可
    - 每个任务保留独立的 Run 日志

使用：
    submit_registration(email_source="outlook", count=5)
    → 持久化 5 个任务并唤醒调度，立即返回 [job_dict, ...]
"""
import logging
import os
import re
import threading
import time
import uuid
from datetime import datetime

from core.codex import retry_service as codex_retry_service
from core import db
from core.operations import run_log as task_run_log
from core.operations import task_gateway as account_task_store
from core.registration.driver_selection import REGISTRATION_DRIVERS, normalize_registration_driver
from core.registration.admission import mark_execution_state
from core.registration.retry_batch import retry_jobs as retry_jobs
from core.registration.retry_policy import _build_retry_info as _build_retry_info
from core.registration.retry_projection import (
    attach_registration_resume_retry_info as attach_registration_resume_retry_info,
)
from core.registration.retry_reads import (
    _RetryFacts as _RetryFacts,
    _prefetch_retry_facts as _prefetch_retry_facts,
    get_retry_info as get_retry_info,
    get_retry_info_bulk as get_retry_info_bulk,
)
from core.registration.retry_results import (
    _created_retry_result as _created_retry_result,
    _followup_retry_result as _followup_retry_result,
    _reused_retry_result as _reused_retry_result,
)
from core.registration.retry_submission import retry_job as retry_job
from core.registration.completed_jobs import (
    close_jobs_for_completed_account_tasks as close_jobs_for_completed_account_tasks,
)
from core.registration.job_scheduler import (
    dispatcher_status as dispatcher_status,
    dispatch_pending_once as dispatch_pending_once,
    notify_dispatch,
    start_dispatcher,
    stop_dispatcher as stop_dispatcher,
)
from core.registration.local_executor import (
    validate_registration_workers,
    _normalize_workers as _normalize_workers,
    get_executor as get_executor,
    configure_submission_workers,
    get_executor_workers,
    registration_executor_status as registration_executor_status,
    close_runtime_executor as close_runtime_executor,
    shutdown_executor as _shutdown_local_executor,
)
from core.email.remail.client import RemailOrderUncertain
from core.registration.account_field_facts import (
    _account_extra as _account_extra,
    _account_login_password as _account_login_password,
    _account_plan_ready as _account_plan_ready,
    _account_twofa_ready as _account_twofa_ready,
    _pending_registration_password as _pending_registration_password,
)
from core.registration.attempt_identity import (
    _attempt_id_for_job as _attempt_id_for_job,
    _attempt_is_deactivated as _attempt_is_deactivated,
    _pre_account_identity_facts_match as _pre_account_identity_facts_match,
    _read_linked_attempt_for_job as _read_linked_attempt_for_job,
    _registration_acquisition_id_for_root as _registration_acquisition_id_for_root,
    _registration_identity_email as _registration_identity_email,
    _registration_identity_facts_match as _registration_identity_facts_match,
    _root_job_id_for_job as _root_job_id_for_job,
)
from core.registration.attempt_resume_facts import (
    _attempt_has_saved_password as _attempt_has_saved_password,
    _pre_account_resume_facts_match as _pre_account_resume_facts_match,
    _pre_account_retry_facts_match as _pre_account_retry_facts_match,
    _pre_account_submission_retry_reason as _pre_account_submission_retry_reason,
    _private_registration_resume_password as _private_registration_resume_password,
    _resume_driver_unsupported as _resume_driver_unsupported,
    _roxy_resume_facts_match as _roxy_resume_facts_match,
)
from core.registration.job_account_facts import (
    _account_for_job as _account_for_job,
    _enrich_account_registration_state as _enrich_account_registration_state,
    _restore_remail_registration_resume_context as _restore_remail_registration_resume_context,
    _with_registration_state as _with_registration_state,
)
from core.registration.job_account_setup import _submit_registration_account_setup as _submit_registration_account_setup
from core.registration.job_account_writeback import (
    bind_registration_email as bind_registration_email,
    persist_registration_core as persist_registration_core,
    recover_registration_attempts as recover_registration_attempts,
)
from core.registration.job_email_acquisition import (
    _prepare_registration_args as _prepare_registration_args,
    _random_display_name as _random_display_name,
    _release_rejected_batch_email as _release_rejected_batch_email,
)
from core.registration.job_email_lifecycle import (
    _mark_completed_registration_email as _mark_completed_registration_email,
    _mark_completed_resume_email as _mark_completed_resume_email,
    _mark_job_email_permanently_unusable as _mark_job_email_permanently_unusable,
    _mark_registration_attempt_deactivated as _mark_registration_attempt_deactivated,
    _release_unconsumed_job_email as _release_unconsumed_job_email,
    _retain_job_email as _retain_job_email,
)
from core.registration.job_execution_state import (
    _PROGRESS_CONTEXT_ATTRS as _PROGRESS_CONTEXT_ATTRS,
    _activate_job as _activate_job,
    _deactivate_job as _deactivate_job,
    adopt_progress_thread_context as adopt_progress_thread_context,
    check_stop_requested as check_stop_requested,
    is_job_worker_active as is_job_worker_active,
    is_stop_requested as is_stop_requested,
    registration_fact_context as registration_fact_context,
    snapshot_progress_thread_context as snapshot_progress_thread_context,
)
from core.registration.job_followup_worker import (
    _claim_job_for_worker as _claim_job_for_worker,
    _run_codex_retry_job as _run_codex_retry_job,
    _run_twofa_retry_job as _run_twofa_retry_job,
)
from core.registration.job_logs import (
    _JobLogContext as _JobLogContext,
    _append_job_log as _append_job_log,
    _now_iso as _now_iso,
    read_job_log as read_job_log,
)
from core.registration.job_progress import (
    _PROGRESS_CHECKPOINTS as _PROGRESS_CHECKPOINTS,
    _advance_registration_checkpoint as _advance_registration_checkpoint,
    _bind_progress_route_context as _bind_progress_route_context,
    _ensure_registration_run_context as _ensure_registration_run_context,
    _persist_job_progress as _persist_job_progress,
    _progress_step_instance as _progress_step_instance,
    report_job_otp_evidence as report_job_otp_evidence,
    report_job_progress as report_job_progress,
    report_registered_account as report_registered_account,
)
from core.registration.job_proxy_acquisition import (
    _acquire_registration_proxy_with_retries as _acquire_registration_proxy_with_retries,
    _registration_proxy_correlation as _registration_proxy_correlation,
)
from core.registration.job_proxy_retry import (
    _is_retryable_registration_proxy_acquisition_error as _is_retryable_registration_proxy_acquisition_error,
    _should_retry_registration_resume_with_new_proxy as _should_retry_registration_resume_with_new_proxy,
    _should_retry_registration_with_new_proxy as _should_retry_registration_with_new_proxy,
)
from core.registration.job_proxy_signals import (
    _cf_proxy_new_ip_unverified_result as _cf_proxy_new_ip_unverified_result,
    _confirmed_registration_cf_proxy_failure as _confirmed_registration_cf_proxy_failure,
    _confirmed_registration_cf_proxy_rotation as _confirmed_registration_cf_proxy_rotation,
    _confirmed_registration_proxy_transport_failure as _confirmed_registration_proxy_transport_failure,
    _has_registration_safety_fence as _has_registration_safety_fence,
    _is_pre_account_transport_failure as _is_pre_account_transport_failure,
    _is_transient_registration_proxy_error as _is_transient_registration_proxy_error,
    _job_uses_local_roxy_snapshot as _job_uses_local_roxy_snapshot,
    _registration_proxy_retry_delay as _registration_proxy_retry_delay,
    _registration_proxy_retry_limit as _registration_proxy_retry_limit,
)
from core.registration.job_run_results import (
    _confirmed_postprocess_email_unusable as _confirmed_postprocess_email_unusable,
    _finish_registration_run as _finish_registration_run,
    _mark_registration_manual_reconcile as _mark_registration_manual_reconcile,
    _mark_registration_request_unknown as _mark_registration_request_unknown,
    _mark_registration_result as _mark_registration_result,
    _persisted_result_error as _persisted_result_error,
    _registration_request_unknown_facts as _registration_request_unknown_facts,
    registration_result_status as registration_result_status,
)
from core.registration.job_stop import (
    cancel_pending_jobs as cancel_pending_jobs,
    request_stop_batch as request_stop_batch,
    request_stop_job as request_stop_job,
)
from core.registration.job_submission import submit_registration as submit_registration
from core.registration.job_worker import _run_one_job as _run_one_job
from core.registration.registration_country import (
    _historical_registration_country as _historical_registration_country,
    _normalize_registration_country as _normalize_registration_country,
    _registration_countries_from_config as _registration_countries_from_config,
    _registration_proxy_country_for_job as _registration_proxy_country_for_job,
    _snapshot_registration_country as _snapshot_registration_country,
)
from core.registration.registration_options import (
    _apply_registration_driver_snapshot as _apply_registration_driver_snapshot,
    _job_proxy_wait_timeout as _job_proxy_wait_timeout,
    _normalize_proxy_wait_timeout as _normalize_proxy_wait_timeout,
    codex_driver_for_registration as codex_driver_for_registration,
    configured_registration_driver as configured_registration_driver,
    registration_config_snapshot as registration_config_snapshot,
    registration_deployment_unavailable as registration_deployment_unavailable,
    registration_driver_choices as registration_driver_choices,
    registration_options_for_job as registration_options_for_job,
    require_registration_deployment as require_registration_deployment,
    validate_registration_driver as validate_registration_driver,
)


logger = logging.getLogger('core.registration_service')

_STOP_EVENTS: dict[int, threading.Event] = {}
_ACTIVE_JOBS: set[int] = set()
_STOP_LOCK = threading.Lock()
_THREAD_CTX = threading.local()


class StopRequested(RuntimeError):
    """用户手动停止注册任务。"""


def shutdown_executor(wait: bool = True) -> None:
    """关闭派发后再释放注册执行器。"""
    stop_dispatcher()
    _shutdown_local_executor(wait=wait)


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


def _enqueue_job(job_id: int, *, account_task_id: int | None = None) -> None:
    """持久保存依赖关系后开放派发，避免其他进程读到尚未完成的入队。"""
    from core.storage.registration.job_commands import mark_dispatch_ready

    if not mark_dispatch_ready(job_id, account_task_id=account_task_id, repository=db):
        raise RuntimeError("注册任务入队记录不存在")
    start_dispatcher()
    notify_dispatch()
