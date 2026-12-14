"""Team 工作区、名单、回执与出站事件的显式映射。"""
from sqlalchemy import BigInteger, Boolean, DateTime, Integer, Text
from sqlalchemy.dialects.postgresql import JSONB

from core.storage.orm.domain_entities import _entity, _fields, _TIMES

TeamReceipt = _entity('team_request_receipts', _fields(
    (Text, 'idempotency_key path fingerprint'), (Integer, 'status_code'),
    (lambda: JSONB(none_as_null=True), 'response_json'),
    (lambda: DateTime(timezone=True), 'created_at'),
), keys=('idempotency_key',))
TeamOutbox = _entity('team_outbox', _fields(
    (BigInteger, 'id aggregate_id'), (Integer, 'attempts'),
    (Text, 'kind aggregate_type dedupe_key status lease_token last_error'),
    (lambda: JSONB(none_as_null=True), 'payload'),
    (lambda: DateTime(timezone=True), 'available_at lease_until'), _TIMES,
))
TeamJoinRequest = _entity('team_join_requests', _fields(
    (BigInteger, 'id team_id selection_id selection_revision task_id run_id batch_id'),
    (Integer, 'requested_count unique_count duplicate_count'),
    (Text, 'operation status waiting_reason_code'),
    (lambda: JSONB(none_as_null=True), 'capacity'), _TIMES,
))
TeamJoinItem = _entity('team_join_request_items', _fields(
    (BigInteger, 'request_id account_id invitation_id input_invitation_id task_id run_id'),
    (Integer, 'ordinal'), (Text, 'email_snapshot acceptance_status execution_status reason_code message'), _TIMES,
), keys=('request_id', 'ordinal'))
TeamExecutionReceipt = _entity('team_execution_receipts', _fields(
    (BigInteger, 'id team_id invitation_id manager_account_id manager_revision execution_fence'),
    (Text, 'request_key workspace_id kind'), (lambda: JSONB(none_as_null=True), 'facts'),
    (lambda: DateTime(timezone=True), 'created_at'),
))
TeamWorkspace = _entity('team_workspaces', _fields(
    (BigInteger, 'id manager_account_id revision manager_revision snapshot_sequence'),
    (Text, 'workspace_id name display_name role last_sync_status'),
    (Integer, 'purchased_seats planned_member_limit confirmed_member_count pending_invite_count'),
    (Boolean, 'members_complete invitations_complete'),
    (lambda: JSONB(none_as_null=True), 'permissions'),
    (lambda: DateTime(timezone=True), 'members_synced_at invitations_synced_at last_synced_at permission_verified_at last_snapshot_at'), _TIMES,
))
TeamMember = _entity('team_members', _fields(
    (BigInteger, 'id team_id account_id last_task_id last_run_id source_revision'),
    (Integer, 'absent_complete_count'),
    (Text, 'identity_key remote_user_id email role membership_state execution_status'),
    (lambda: DateTime(timezone=True), 'joined_at last_verified_at'), _TIMES,
))
TeamInvitation = _entity('team_invitations', _fields(
    (BigInteger, 'id team_id account_id last_task_id last_run_id execution_fence manager_revision'),
    (Text, 'target_key email_snapshot remote_invitation_id invitation_state membership_state execution_status stage waiting_reason_code reason_code error_message'),
    (Boolean, 'invite_only active seat_reserved local_saved'), (Integer, 'absent_complete_count'),
    (lambda: DateTime(timezone=True), 'last_verified_at'), _TIMES,
))

TeamOwnership = _entity('team_account_ownership', _fields(
    (BigInteger, 'account_id team_id invitation_id'), (Text, 'kind'),
    (Integer, 'absent_complete_count'), _TIMES,
), keys=('account_id',))
