"""注册任务仓储公开入口。"""
from __future__ import annotations

from typing import Any

from core.storage.registration.jobs_repository import (  # noqa: F401
    begin_job_route_attempt,
    cancel_pending_jobs,
    claim_job_for_execution,
    claim_registration_batch_email,
    count_registration_jobs_by_batch_email,
    create_job,
    create_retry_job,
    delete_job,
    delete_jobs,
    finish_job_progress,
    get_accounts_for_jobs,
    get_job,
    get_latest_registration_job_for_account,
    get_successful_retries_for_jobs,
    get_successful_retry_for_job,
    list_jobs,
    record_job_otp_evidence,
    recover_interrupted_registration_jobs,
    transition_job_status,
    update_job,
    update_job_progress,
)

_NAMES = {
    "create_job", "create_retry_job", "update_job", "transition_job_status", "claim_job_for_execution",
    "cancel_pending_jobs", "update_job_progress", "begin_job_route_attempt", "record_job_otp_evidence",
    "finish_job_progress", "recover_interrupted_registration_jobs",
    "list_jobs", "get_job", "get_latest_registration_job_for_account",
    "count_registration_jobs_by_batch_email", "claim_registration_batch_email",
    "get_successful_retry_for_job", "get_successful_retries_for_jobs",
    "get_accounts_for_jobs", "delete_job", "delete_jobs",
}
_REGISTRATION_NAMES = {
    "create_attempt", "ensure_attempt_for_job", "get_attempt", "get_attempt_by_job", "list_attempts",
    "advance_checkpoint", "mark_request_unknown", "mark_manual_reconcile", "start_run", "retry_run",
    "list_runs", "get_run", "finish_run", "persist_core_account", "events", "backfill", "verify",
    "recover_interrupted_runs", "list_events", "mark_checkpoint", "record_checkpoint", "persist_account_core",
}


def __getattr__(name: str) -> Any:
    if name in _REGISTRATION_NAMES:
        from core.storage import registration

        return getattr(registration, name)
    raise AttributeError(name)


__all__ = sorted(_NAMES | _REGISTRATION_NAMES)
