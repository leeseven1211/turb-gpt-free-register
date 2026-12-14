"""批量管理实体显式映射；不声明关系、不反射或创建表。"""

from sqlalchemy import BigInteger, Boolean, DateTime, FetchedValue, Integer, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import mapped_column

from core.storage.orm.base import Base


def _model(name, table, *, primary="id", text="", bigint="", integer="", dates="", json="", boolean=""):
    fields = {"__tablename__": table, "__table_args__": {"schema": "turb"}}
    for key in primary.split():
        fields[key] = mapped_column(Integer if key in ("chunk_index", "ordinal") else BigInteger, primary_key=True)
    for names, kind in (
        (text, Text),
        (bigint, BigInteger),
        (integer, Integer),
        (dates, DateTime(timezone=True)),
        (json, JSONB),
        (boolean, Boolean),
    ):
        for key in names.split():
            fields[key] = mapped_column(kind, nullable=True, server_default=FetchedValue())
    return type(name, (Base,), fields)


OperationSelection = _model(
    "OperationSelection",
    "operation_selections",
    text="selection_kind request_key request_hash action_key parameters_hash config_revision status owner_id error_code",
    bigint="selection_revision total_count consumed_by_batch_id consumed_by_round_id basis_batch_id "
    "observed_summary_revision basis_summary_revision fence",
    integer="query_version action_version attempts",
    dates="selected_at expires_at lease_until next_attempt_at created_at updated_at preflight_at",
    json="query_spec parameters config_snapshot error_detail preflight_summary",
    boolean="counts_changed_since_request",
)
OperationSelectionTarget = _model(
    "OperationSelectionTarget",
    "operation_selection_targets",
    text="target_kind",
    bigint="selection_id target_id ordinal canonical_target_id source_target_round_id "
    "source_run_id_snapshot latest_requested_round_id current_projection_revision",
    json="display_snapshot match_evidence baseline current_contribution",
)
OperationBatchControl = _model(
    "OperationBatchControl",
    "operation_batch_controls",
    primary="batch_id",
    text="action_key config_revision request_key request_hash state",
    bigint="selection_id initial_round_id control_revision summary_revision next_round_no",
    integer="manager_version action_version result_version desired_workers",
    dates="projected_at last_expand_at archived_at purge_started_at created_at updated_at",
    json="parameters config_snapshot counts metrics",
    boolean="is_paused",
)
OperationBatchRound = _model(
    "OperationBatchRound",
    "operation_batch_rounds",
    text="request_kind request_key request_hash state unmaterialized_bucket control_action owner_id "
    "completion_reason preparation_error_code",
    bigint="batch_id round_no member_selection_id target_count materialized_count materialization_cursor "
    "control_revision control_command_id summary_revision fence",
    dates="lease_until next_attempt_at created_at frozen_at completed_at",
    json="counts metrics",
)
OperationTargetRound = _model(
    "OperationTargetRound",
    "operation_batch_target_rounds",
    text="admission_state chain_state owner_id outcome reason_code",
    bigint="batch_id round_id member_target_id canonical_target_id ordinal source_revision applied_revision "
    "fence blocker_task_id_snapshot blocker_run_id_snapshot retry_from_target_round_id next_execution_generation",
    integer="prepare_attempts result_version",
    dates="chain_started_at chain_closed_at lease_until next_prepare_at projected_at created_at",
    json="result applied_contribution",
)
OperationRunLink = _model(
    "OperationRunLink",
    "operation_batch_run_links",
    text="step_key relation archive_state result_archive_ref",
    bigint="target_round_id task_id run_id task_id_snapshot run_id_snapshot execution_generation",
    dates="created_at",
)
OperationProjectionOutbox = _model(
    "OperationProjectionOutbox",
    "operation_projection_outbox",
    text="event_key consumer_kind source_kind event_kind error_code",
    bigint="target_round_id task_id task_id_snapshot source_id source_revision",
    integer="attempts",
    dates="available_at processed_at created_at",
)
OperationBatchControlCommand = _model(
    "OperationBatchControlCommand",
    "operation_batch_control_commands",
    text="request_key request_hash action scope_kind state owner_id error_code",
    bigint="batch_id scope_round_id through_round_no expected_control_revision result_control_revision "
    "next_round_id settlement_cursor fence",
    dates="lease_until created_at completed_at",
)
OperationMutationCommand = _model(
    "OperationMutationCommand",
    "operation_bulk_mutation_commands",
    text="request_key_hash operation payload_hash",
    bigint="task_id",
    integer="duplicate_count chunk_size",
    json="input_targets targets parameters result",
    dates="created_at completed_at",
)
OperationMutationReceipt = _model(
    "OperationMutationReceipt",
    "operation_bulk_mutation_receipts",
    primary="command_id chunk_index",
    text="execution_id outcome",
    bigint="run_id",
    json="items",
    dates="committed_at",
)
OperationTerminateTarget = _model(
    "OperationTerminateTarget",
    "operation_bulk_terminate_targets",
    primary="command_id ordinal",
    text="task_type source_system initial_status reason_code",
    bigint="task_id run_id",
)
