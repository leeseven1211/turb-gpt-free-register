"""固定场景的数据准备与独立观测；不接收 SQL、表身份或连接。"""
from core.storage.teams import repository as store
from tests.storage_support.isolation import require_isolated


def facts_invitation_1(at, execution, fixture_accounts, fixture_at, fixture_team, linked, state):
    require_isolated()
    with store.transaction() as conn:
        return store._one(conn, f"\n                INSERT INTO {store.table('team_invitations')}\n                    (team_id,target_key,account_id,email_snapshot,invitation_state,\n                     membership_state,execution_status,active,seat_reserved,last_verified_at)\n                VALUES (%s,%s,%s,'leave-1@example.test',%s,'joined',%s,TRUE,TRUE,%s)\n                RETURNING *\n            ", (fixture_team['id'], 'account:leaving' if linked else 'email:leaving', fixture_accounts[1] if linked else None, state, execution, at or fixture_at))


def facts_owner_2(fixture_accounts):
    require_isolated()
    with store.transaction() as conn:
        return store._one(conn, f"SELECT * FROM {store.table('team_account_ownership')} WHERE account_id=%s", (fixture_accounts[1],))


def facts_late_leave_does_not_erase_a_newer_confirmed_rejoin_3(fixture_member, later):
    require_isolated()
    with store.transaction() as conn:
        store._one(conn, f"UPDATE {store.table('team_members')} SET last_verified_at=%s WHERE id=%s RETURNING id", (later, fixture_member['id']))


def facts_management_version_change_does_not_invalidate_members_own_leave_4(fixture_team):
    require_isolated()
    with store.transaction() as conn:
        store._one(conn, f"UPDATE {store.table('team_workspaces')} SET manager_revision=manager_revision+1 WHERE id=%s RETURNING id", (fixture_team['id'],))


def facts_target_becoming_manager_retains_manager_binding_after_remote_leave_5(fixture_accounts, fixture_team):
    require_isolated()
    with store.transaction() as conn:
        store._one(conn, f"UPDATE {store.table('team_workspaces')} SET manager_account_id=%s,manager_revision=manager_revision+1 WHERE id=%s RETURNING id", (fixture_accounts[1], fixture_team['id']))


def facts_original_remote_receipt_survives_a_subsequent_local_identity_conflict_6(fixture_accounts, fixture_checked, fixture_member, fixture_team):
    require_isolated()
    with store.transaction() as conn:
        store.save_execution_receipt(fixture_team['id'], request_key='leave-original', workspace_id=fixture_team['workspace_id'], manager_account_id=fixture_team['manager_account_id'], manager_revision=fixture_team['manager_revision'], execution_fence=456, kind='member_leave', facts={'actor_account_id': fixture_accounts[1], 'member_id': fixture_member['id'], 'remote_user_id': 'leaving-user', 'checked_at': fixture_checked}, conn=conn)


def facts_original_remote_receipt_survives_a_subsequent_local_identity_conflict_7():
    require_isolated()
    with store.transaction() as conn:
        receipt = store._one(conn, f"SELECT * FROM {store.table('team_execution_receipts')} WHERE request_key='leave-original'")
    return receipt


def facts_departure_only_releases_ownership_belonging_to_the_target_team_8(fixture_accounts, other):
    require_isolated()
    with store.transaction() as conn:
        store._one(conn, f"UPDATE {store.table('team_account_ownership')} SET team_id=%s WHERE account_id=%s RETURNING account_id", (other['id'], fixture_accounts[1]))


def facts_manager_selection_waits_for_that_members_active_leave_9(leaving):
    require_isolated()
    with store.transaction() as conn:
        store._one(conn, f"UPDATE {store.table('operation_runs')} SET status='failed' WHERE id=%s RETURNING id", (leaving['run']['id'],))
