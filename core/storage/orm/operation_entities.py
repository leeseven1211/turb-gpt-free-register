"""统一任务实体显式映射；仅声明现存字段，不反射、不建表。"""
from sqlalchemy import BigInteger, Boolean, DateTime, FetchedValue, Integer, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import mapped_column

from core.storage.orm.base import Base


def _entity(name, table, *, text="", bigint="", integer="", dates="", json="", boolean=""):
    """按现存 schema 的类型组声明列；无关系或隐式加载。"""
    fields = {"__tablename__": table, "__table_args__": {"schema": "turb"},
              "id": mapped_column(BigInteger, primary_key=True)}
    for names, kind in ((text, Text), (bigint, BigInteger), (integer, Integer),
                        (dates, DateTime(timezone=True)), (json, JSONB), (boolean, Boolean)):
        for key in names.split():
            fields[key] = mapped_column(kind, nullable=True, server_default=FetchedValue())
    return type(name, (Base,), fields)


RegistrationAttempt = _entity(
    "RegistrationAttempt", "registration_attempts",
    text="attempt_uuid email_snapshot checkpoint remote_identity_state remote_account_state local_account_state target_status",
    bigint="source_root_job_id account_id root_task_id",
    dates="created_at updated_at completed_at", json="data",
)
OperationBatch = _entity(
    "OperationBatch", "operation_batches",
    text="batch_uuid source_system source_id batch_type title status projection_status projection_error created_by",
    integer="requested_count queued_count running_count success_count partial_count failed_count attention_count "
            "stopped_count cancelled_count skipped_count projection_attempts",
    dates="projection_requested_at projection_started_at projection_updated_at projection_next_retry_at created_at completed_at",
    json="data",
)
OperationTask = _entity(
    "OperationTask", "operation_tasks",
    text="task_uuid source_system source_id task_type target_type email_snapshot requested_action status "
         "target_status current_stage error_category error_code error_message trigger",
    bigint="batch_id parent_task_id root_task_id target_id attempt_id account_id team_id last_run_id",
    dates="created_at updated_at completed_at", json="next_actions data",
)
OperationRun = _entity(
    "OperationRun", "operation_runs",
    text="run_uuid source_system source_id status execution_id resource_family cancellation_token cancel_reason "
         "progress_stage error_category error_code error_message log_file",
    bigint="task_id batch_id account_id duration_ms diagnostic_revision",
    integer="run_no worker_pid",
    dates="next_attempt_at cancel_requested_at settling_at heartbeat_at started_at completed_at created_at diagnostic_updated_at",
    json="progress_steps result_summary diagnostic data",
)
OperationEvent = _entity(
    "OperationEvent", "operation_events",
    text="event_uuid source_system source_id level stage event_type error_category error_code message",
    bigint="task_id run_id", dates="created_at", json="detail",
)
DiagnosticRevision = _entity(
    "DiagnosticRevision", "operation_diagnostic_revisions",
    text="change_key batch_key run_uuid task_uuid reason rule_id proposal_hash",
    bigint="run_id from_revision to_revision", integer="rule_version", dates="created_at",
    json="before_diagnostic after_diagnostic basis_fingerprint rule_context",
)
DiagnosticManifest = _entity(
    "DiagnosticManifest", "operation_diagnostic_manifests",
    text="batch_key manifest_hash task_uuid", bigint="command_id task_id", dates="created_at", json="manifest",
)
