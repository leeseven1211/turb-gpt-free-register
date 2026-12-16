"""注册持久事实入口，调度 schema 初始化并兼容原仓储接口。"""

from __future__ import annotations

from datetime import datetime, timezone

from core.storage import postgres as postgres_store
from core.storage.registration.fact_codec import (
    _json_value as _json_value,
    _json as _json,
    _decode as _decode,
    _row as _row,
)
from core.storage.registration.fact_schema import (
    _table_exists as _table_exists,
    _migration_completed as _migration_completed,
    _ensure_registration_schema,
)
from core.storage.registration.fact_backfill import (
    _migrate_legacy_checkpoints as _migrate_legacy_checkpoints,
    _legacy_run_status as _legacy_run_status,
    backfill,
    verify,
)
from core.storage.registration.attempt_reads import (
    _attempt_from_cursor as _attempt_from_cursor,
    get_attempt,
    get_attempts_by_ids as get_attempts_by_ids,
    get_attempt_by_job,
    get_attempts_for_root_jobs,
    get_latest_attempt_by_account as get_latest_attempt_by_account,
    get_latest_attempts_by_accounts as get_latest_attempts_by_accounts,
    list_attempts,
)
from core.storage.registration.attempt_writes import (
    create_attempt,
    ensure_attempt_for_job,
    persist_core_account,
)
from core.storage.registration.checkpoints import (
    _validate_checkpoint as _validate_checkpoint,
    _validate_remote as _validate_remote,
    _insert_event as _insert_event,
    advance_checkpoint,
    mark_request_unknown,
    mark_manual_reconcile,
    events,
)
from core.storage.registration.run_repository import (
    start_run,
    retry_run,
    list_runs,
    get_run,
    finish_run,
)
from core.storage.registration.diagnostic_corrections import (
    correct_run_failure_diagnostics as correct_run_failure_diagnostics,
)
from core.storage.registration.run_recovery import (
    recover_interrupted_runs,
    recover_stale_runs as recover_stale_runs,
    close_stuck_running_jobs as close_stuck_running_jobs,
    close_jobs_for_interrupted_runs as close_jobs_for_interrupted_runs,
)
from core.storage.registration.resume_context import (
    _require_current_execution as _require_current_execution,
    get_private_resume_context as get_private_resume_context,
    _browser_resume_connection as _browser_resume_connection,
    save_browser_resume_context as save_browser_resume_context,
    has_unresolved_submission_facts as has_unresolved_submission_facts,
    save_password_checkpoint as save_password_checkpoint,
    save_totp_checkpoint as save_totp_checkpoint,
)
from core.storage.registration.route_authorization import (
    _route_resume_authorized as _route_resume_authorized,
    _route_preauth_authorized as _route_preauth_authorized,
    _route_preauth_email_confirmed as _route_preauth_email_confirmed,
    _route_first_profile_allowed as _route_first_profile_allowed,
    authorize_route_resume as authorize_route_resume,
)
from core.storage.registration.submission_facts import (
    record_submission_fact,
)
from core.storage.registration.password_submission import (
    supersede_saved_password_login_submission as supersede_saved_password_login_submission,
    _complete_saved_password_login_submission as _complete_saved_password_login_submission,
)


CHECKPOINTS = (
    "created",
    "email_claimed",
    "auth_started",
    "password_request_started",
    "password_confirmed",
    "otp_started",
    "otp_confirmed",
    "account_request_started",
    "account_confirmed",
    "token_obtained",
    "core_persisted",
    "postprocessing",
    "completed",
    "manual_reconcile",
    "failed",
)
CHECKPOINT_RANK = {value: index for index, value in enumerate(CHECKPOINTS)}
# Values emitted by the pre-B operation projection.  These are data migrations,
# not aliases accepted by runtime state transitions: after init() every Attempt
# has a value from CHECKPOINTS and the original value is retained in data.
LEGACY_CHECKPOINT_MAP = {
    "registered": "core_persisted",
    "email_verification_pending": "account_request_started",
}
REMOTE_STATES = {"not_started", "request_unknown", "confirmed", "rejected"}
LOCAL_ACCOUNT_STATES = {"none", "token_obtained", "persisted"}
RUN_STATUSES = {
    "queued", "running", "success", "partial_success", "failed", "stopped",
    "cancelled", "interrupted", "request_unknown", "manual_reconcile",
}
TERMINAL_RUN_STATUSES = RUN_STATUSES - {"queued", "running"}
ACTIVE_RUN_STATUSES = ("queued", "running")

_READY_KEY = ""
_LAST_LEGACY_CHECKPOINT_MIGRATED = 0
_SCHEMA_VERSION = 3
_SCHEMA_MIGRATIONS = "registration_schema_migrations"
_SENSITIVE_PARTS = ("password", "otp", "secret", "authorization", "cookie", "token")


def _table(name: str) -> str:
    return postgres_store.qualified(name)



def _connect():
    from psycopg.rows import dict_row

    return postgres_store.connect(row_factory=dict_row)



def _now() -> datetime:
    return datetime.now(timezone.utc)



def reset_ready() -> None:
    global _READY_KEY, _LAST_LEGACY_CHECKPOINT_MIGRATED
    _READY_KEY = ""
    _LAST_LEGACY_CHECKPOINT_MIGRATED = 0



def init() -> None:
    """Install registration facts once per business schema, on startup or the first write."""
    global _READY_KEY, _LAST_LEGACY_CHECKPOINT_MIGRATED
    url = postgres_store.database_url()
    if not url:
        raise RuntimeError("注册事实存储需要配置可用的 DATABASE_URL")
    ready_key = f"{url}::{postgres_store.schema_name()}"
    if _READY_KEY == ready_key:
        return
    _LAST_LEGACY_CHECKPOINT_MIGRATED = _ensure_registration_schema()
    _READY_KEY = ready_key



list_events = events

mark_checkpoint = advance_checkpoint

record_checkpoint = advance_checkpoint

persist_account_core = persist_core_account



__all__ = [
    "CHECKPOINTS", "CHECKPOINT_RANK", "LEGACY_CHECKPOINT_MAP", "REMOTE_STATES", "LOCAL_ACCOUNT_STATES", "RUN_STATUSES",
    "init", "reset_ready", "create_attempt", "ensure_attempt_for_job", "get_attempt", "get_attempt_by_job", "get_attempts_for_root_jobs",
    "list_attempts", "advance_checkpoint", "mark_request_unknown", "mark_manual_reconcile", "start_run",
    "retry_run", "list_runs", "get_run", "finish_run", "persist_core_account", "record_submission_fact", "events", "list_events",
    "mark_checkpoint", "record_checkpoint", "persist_account_core", "recover_interrupted_runs",
    "backfill", "verify",
]


# 纯授权判定的公开业务名；旧私有名称保留供存储内部及历史替换。
route_preauth_authorized = _route_preauth_authorized
