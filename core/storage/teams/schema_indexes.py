"""Team 领域查询索引，按原顺序创建。"""
from core.storage import postgres
from core.storage.teams import schema


def _table(name):
    return schema._table(name)


def apply(cur):
    indexes = (
        ("team_workspaces_manager_idx", "team_workspaces", "(manager_account_id, id DESC)"),
        ("team_workspaces_role_idx", "team_workspaces", "(role, id DESC)"),
        ("team_workspaces_sync_idx", "team_workspaces", "(last_sync_status, id DESC)"),
        ("team_members_state_idx", "team_members", "(team_id, membership_state, id)"),
        ("team_members_role_idx", "team_members", "(team_id, role, id)"),
        ("team_members_account_idx", "team_members", "(account_id, team_id) WHERE account_id IS NOT NULL"),
        ("team_members_joined_account_idx", "team_members",
         "(account_id, team_id) WHERE membership_state='joined' AND account_id IS NOT NULL"),
        ("team_members_unlinked_email_idx", "team_members",
         "(lower(btrim(COALESCE(email,'')))) WHERE account_id IS NULL AND membership_state='joined'"),
        ("team_invitations_state_idx", "team_invitations",
         "(team_id, invitation_state, updated_at DESC, id DESC)"),
        ("team_invitations_membership_idx", "team_invitations",
         "(team_id, membership_state, updated_at DESC, id DESC)"),
        ("team_invitations_execution_idx", "team_invitations",
         "(team_id, execution_status, updated_at DESC, id DESC)"),
        ("team_invitations_stage_idx", "team_invitations",
         "(team_id, stage, updated_at DESC, id DESC)"),
        ("team_invitations_list_idx", "team_invitations", "(team_id, updated_at DESC, id DESC)"),
        ("team_invitations_active_idx", "team_invitations", "(team_id, target_key) WHERE active"),
        ("team_invitations_processing_idx", "team_invitations",
         "(team_id, account_id, target_key, updated_at) WHERE active AND execution_status IN "
         "('queued','running','waiting','cancelling','settling','stopping')"),
        ("team_invitations_account_idx", "team_invitations", "(account_id, team_id) WHERE account_id IS NOT NULL"),
        ("team_invitations_unlinked_email_idx", "team_invitations",
         "(lower(btrim(COALESCE(email_snapshot,'')))) WHERE account_id IS NULL"),
        ("team_account_ownership_team_idx", "team_account_ownership", "(team_id, account_id)"),
        ("team_binding_probes_status_idx", "team_binding_probes", "(status, id)"),
        ("team_join_requests_team_idx", "team_join_requests", "(team_id, id DESC)"),
        ("team_join_request_items_status_idx", "team_join_request_items",
         "(request_id, acceptance_status, ordinal)"),
        ("team_join_request_items_invitation_idx", "team_join_request_items",
         "(invitation_id, request_id) WHERE invitation_id IS NOT NULL"),
        ("team_execution_receipts_invitation_idx", "team_execution_receipts", "(invitation_id, id)"),
        ("team_outbox_pending_idx", "team_outbox",
         "(available_at, id) WHERE status IN ('pending','processing')"),
    )
    for name, table, definition in indexes:
        cur.execute(f"CREATE INDEX IF NOT EXISTS {postgres.quote_identifier(name)} ON {_table(table)} {definition}")
    unique_indexes = (
        ("team_members_remote_user_uidx", "team_members",
         "(team_id, remote_user_id) WHERE remote_user_id IS NOT NULL"),
        ("team_invitations_remote_uidx", "team_invitations",
         "(team_id, remote_invitation_id) WHERE remote_invitation_id IS NOT NULL"),
        ("team_invitations_account_uidx", "team_invitations",
         "(team_id, account_id) WHERE account_id IS NOT NULL"),
    )
    for name, table, definition in unique_indexes:
        cur.execute(
            f"CREATE UNIQUE INDEX IF NOT EXISTS {postgres.quote_identifier(name)} "
            f"ON {_table(table)} {definition}"
        )
