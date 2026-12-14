"""固定场景的数据准备与独立观测；不接收 SQL、表身份或连接。"""
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def facts__team_1(fixture_manager_id, workspace_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('team_workspaces')} (workspace_id,manager_account_id) VALUES (%s,%s) RETURNING id", (workspace_id, fixture_manager_id))
        return cur.fetchone()[0]


def facts_initializer_is_idempotent_and_creates_all_domain_tables_2(fixture_schema):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute('SELECT tablename FROM pg_tables WHERE schemaname=%s', (fixture_schema,))
        actual = {row[0] for row in cur.fetchall()}
    return actual


def facts_invitation_reads_preserve_external_mode_after_email_matches_local_account_5(team_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('team_invitations')} (team_id,target_key,email_snapshot,invite_only) VALUES (%s,'email:manager','manager@example.test',TRUE) RETURNING id", (team_id,))
        invitation_id = cur.fetchone()[0]
    return invitation_id


def facts_unknown_counts_and_remote_facts_remain_null_6(team_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT purchased_seats,planned_member_limit,confirmed_member_count,pending_invite_count,last_synced_at,members_complete,invitations_complete FROM {postgres.qualified('team_workspaces')} WHERE id=%s", (team_id,))
        row = cur.fetchone()
    return row


def facts_zero_purchased_seats_is_valid_but_zero_local_limit_is_rejected_7(team_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('team_workspaces')} SET purchased_seats=0 WHERE id=%s", (team_id,))


def facts_zero_purchased_seats_is_valid_but_zero_local_limit_is_rejected_8(team_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('team_workspaces')} SET planned_member_limit=0 WHERE id=%s", (team_id,))


def facts_account_business_ownership_is_unique_across_teams_9(first, fixture_manager_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('team_account_ownership')} (account_id,team_id,kind) VALUES (%s,%s,'manager')", (fixture_manager_id, first))


def facts_account_business_ownership_is_unique_across_teams_10(fixture_manager_id, second):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('team_account_ownership')} (account_id,team_id,kind) VALUES (%s,%s,'member')", (fixture_manager_id, second))


def facts_remote_membership_history_can_preserve_cross_team_facts_11(first, fixture_manager_id, second):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        for team_id in (first, second):
            cur.execute(f"INSERT INTO {postgres.qualified('team_members')} (team_id,identity_key,remote_user_id,account_id,membership_state) VALUES (%s,'remote:user','user',%s,'joined')", (team_id, fixture_manager_id))
        cur.execute(f"SELECT count(*) FROM {postgres.qualified('team_members')} WHERE account_id=%s AND membership_state='joined'", (fixture_manager_id,))
        observed_11_0 = cur.fetchone()[0]
        observed_11_1 = 2
    return observed_11_0, observed_11_1


def facts_invitation_target_is_unique_within_team_12(team_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('team_invitations')} (team_id,target_key,email_snapshot) VALUES (%s,'email:one','one@example.test')", (team_id,))


def facts_invitation_target_is_unique_within_team_13(team_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('team_invitations')} (team_id,target_key,email_snapshot) VALUES (%s,'email:one','one@example.test')", (team_id,))


def facts_outbox_lease_state_requires_token_and_expiry_14():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('team_outbox')} (kind,aggregate_type,aggregate_id,dedupe_key,status) VALUES ('sync','team',1,'missing-lease','processing')")


def facts_auth_context_cannot_be_saved_for_another_workspace_15(fixture_manager_id, team_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('team_auth_contexts')} (account_id,team_id,workspace_id,identity_ref,encrypted_context) VALUES (%s,%s,'workspace-other','user-id','encrypted-value')", (fixture_manager_id, team_id))


def facts_old_manager_receipt_survives_but_workspace_mismatch_is_rejected_16(fixture_manager_id, team_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('team_workspaces')} SET manager_revision=2 WHERE id=%s", (team_id,))
        cur.execute(f"INSERT INTO {postgres.qualified('team_execution_receipts')} (team_id,request_key,workspace_id,manager_account_id,manager_revision,execution_fence,kind) VALUES (%s,'old-manager','workspace-correct',%s,1,1,'invite') RETURNING manager_revision", (team_id, fixture_manager_id))
        observed_16_0 = cur.fetchone()[0]
        observed_16_1 = 1
    return observed_16_0, observed_16_1


def facts_old_manager_receipt_survives_but_workspace_mismatch_is_rejected_17(fixture_manager_id, team_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('team_execution_receipts')} (team_id,request_key,workspace_id,manager_account_id,manager_revision,execution_fence,kind) VALUES (%s,'wrong-workspace','workspace-other',%s,1,1,'invite')", (team_id, fixture_manager_id))


def facts_member_and_invitation_sync_times_can_be_recorded_separately_18(team_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('team_workspaces')} SET members_synced_at='2026-11-27T01:00:00Z',invitations_synced_at='2026-11-27T02:00:00Z' WHERE id=%s", (team_id,))
        cur.execute(f"SELECT members_synced_at < invitations_synced_at FROM {postgres.qualified('team_workspaces')} WHERE id=%s", (team_id,))
        observed_18_0 = cur.fetchone()[0]
    return observed_18_0


def facts_same_account_cannot_have_two_intents_even_with_different_keys_19(fixture_manager_id, team_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('team_invitations')} (team_id,target_key,account_id) VALUES (%s,'account:first',%s)", (team_id, fixture_manager_id))


def facts_same_account_cannot_have_two_intents_even_with_different_keys_20(fixture_manager_id, team_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('team_invitations')} (team_id,target_key,account_id) VALUES (%s,'account:second',%s)", (team_id, fixture_manager_id))


def facts_member_keeps_narrow_latest_execution_status_23(team_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('team_members')} (team_id,identity_key,last_task_id,last_run_id,execution_status) VALUES (%s,'remote:member',20,30,'partial_success') RETURNING execution_status", (team_id,))
        observed_23_0 = cur.fetchone()[0]
        observed_23_1 = 'partial_success'
    return observed_23_0, observed_23_1


def facts_ownership_absence_counter_starts_at_zero_and_rejects_negative_26(fixture_manager_id, team_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('team_account_ownership')} (account_id,team_id,kind) VALUES (%s,%s,'manager') RETURNING absent_complete_count", (fixture_manager_id, team_id))
        observed_26_0 = cur.fetchone()[0]
        observed_26_1 = 0
    return observed_26_0, observed_26_1


def facts_ownership_absence_counter_starts_at_zero_and_rejects_negative_27(fixture_manager_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('team_account_ownership')} SET absent_complete_count=-1 WHERE account_id=%s", (fixture_manager_id,))


def facts_processing_index_covers_only_active_execution_states_28(fixture_schema):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute('SELECT indexdef FROM pg_indexes WHERE schemaname=%s AND indexname=%s', (fixture_schema, 'team_invitations_processing_idx'))
        row = cur.fetchone()
    return row


def facts_unlinked_email_indexes_match_account_normalization_29(fixture_schema):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute('SELECT indexname,indexdef FROM pg_indexes WHERE schemaname=%s AND indexname=ANY(%s::text[])', (fixture_schema, ['team_members_unlinked_email_idx', 'team_invitations_unlinked_email_idx']))
        definitions = dict(cur.fetchall())
    return definitions


def add_member_remote(team_id, key):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('team_members')} (team_id,identity_key,remote_user_id) VALUES (%s,%s,'remote-id')", (team_id,key))


def add_invitation_remote(team_id, key):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('team_invitations')} (team_id,target_key,remote_invitation_id) VALUES (%s,%s,'remote-id')", (team_id,key))


def member_absence_counter(team_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('team_members')} (team_id,identity_key) VALUES (%s,'remote:absence') RETURNING id,absent_complete_count", (team_id,))
        return cur.fetchone()


def invitation_absence_counter(team_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('team_invitations')} (team_id,target_key) VALUES (%s,'remote:absence') RETURNING id,absent_complete_count", (team_id,))
        return cur.fetchone()


def negative_member_absence(row_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('team_members')} SET absent_complete_count=-1 WHERE id=%s", (row_id,))


def negative_invitation_absence(row_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('team_invitations')} SET absent_complete_count=-1 WHERE id=%s", (row_id,))
