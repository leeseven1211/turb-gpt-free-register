"""注册任务现有仓储入口，供领域调用及旧 db 使用。"""
from core.storage.registration.job_batch_emails import (
    claim_registration_batch_email as claim_registration_batch_email,
    count_registration_jobs_by_batch_email as count_registration_jobs_by_batch_email,
)
from core.storage.registration.job_creation import (
    _new_job_row as _new_job_row,
    create_job as create_job,
    create_retry_job as create_retry_job,
)
from core.storage.registration.job_deletion import delete_job as delete_job, delete_jobs as delete_jobs
from core.storage.registration.job_legacy_callbacks import _patch_job as _patch_job
from core.storage.registration.job_progress import (
    JOB_PROGRESS_STAGES as JOB_PROGRESS_STAGES,
    _JOB_PROGRESS_KEYS as _JOB_PROGRESS_KEYS,
    _JOB_PROGRESS_STATES as _JOB_PROGRESS_STATES,
    update_job_progress as update_job_progress,
)
from core.storage.registration.job_reads import (
    get_job as get_job,
    get_latest_registration_job_for_account as get_latest_registration_job_for_account,
    get_successful_retries_for_jobs as get_successful_retries_for_jobs,
    get_successful_retry_for_job as get_successful_retry_for_job,
    list_jobs as list_jobs,
)
from core.storage.registration.job_recovery import (
    recover_interrupted_registration_jobs as recover_interrupted_registration_jobs,
)
from core.storage.registration.job_retry_accounts import (
    get_accounts_for_jobs as get_accounts_for_jobs,
    list_retry_root_jobs as list_retry_root_jobs,
    retry_account_projection as retry_account_projection,
)
from core.storage.registration.job_route_progress import (
    begin_job_route_attempt as begin_job_route_attempt,
    finish_job_progress as finish_job_progress,
    record_job_otp_evidence as record_job_otp_evidence,
)
from core.storage.registration.job_status import (
    _cancel_queued_registration_runs as _cancel_queued_registration_runs,
    cancel_pending_jobs as cancel_pending_jobs,
    claim_job_for_execution as claim_job_for_execution,
    transition_job_status as transition_job_status,
    update_job as update_job,
)
