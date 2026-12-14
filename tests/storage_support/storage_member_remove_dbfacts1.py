"""固定场景的数据准备与独立观测；不接收 SQL、表身份或连接。"""
from datetime import timedelta
from core.storage.teams import repository as store
from tests.storage_support.isolation import require_isolated


def facts_unlinked_external_member_and_completed_invitation_are_released_1(fixture_at, fixture_team):
    require_isolated()
    with store.transaction() as conn:
        invitation = store._one(conn, f"\n                INSERT INTO {store.table('team_invitations')}\n                    (team_id,target_key,email_snapshot,invite_only,invitation_state,\n                     membership_state,execution_status,active,seat_reserved,last_verified_at)\n                VALUES (%s,'external','external@example.test',TRUE,'accepted',\n                        'joined','success',TRUE,TRUE,%s) RETURNING *\n            ", (fixture_team['id'], fixture_at))
    return invitation


def facts_late_receipt_preserves_newer_confirmed_membership_2(fixture_member, later):
    require_isolated()
    with store.transaction() as conn:
        store._one(conn, f"UPDATE {store.table('team_members')} SET last_verified_at=%s WHERE id=%s RETURNING id", (later, fixture_member['id']))


def facts_target_becoming_manager_is_preserved_3(fixture_accounts, fixture_team):
    require_isolated()
    with store.transaction() as conn:
        store._one(conn, f"UPDATE {store.table('team_workspaces')} SET manager_account_id=%s WHERE id=%s RETURNING id", (fixture_accounts[1], fixture_team['id']))


def facts_newer_join_evidence_keeps_its_occupation_after_old_remove_4(fixture_checked, invitation):
    require_isolated()
    with store.transaction() as conn:
        store._one(conn, f"UPDATE {store.table('team_invitations')} SET membership_state='joined',last_verified_at=%s WHERE id=%s RETURNING id", (fixture_checked + timedelta(seconds=5), invitation['id']))


def facts_external_join_terminal_releases_independent_remove_occupation_5(fixture_at, fixture_team):
    require_isolated()
    with store.transaction() as conn:
        invitation = store._one(conn, f"\n                INSERT INTO {store.table('team_invitations')}\n                    (team_id,target_key,email_snapshot,invite_only,invitation_state,\n                     membership_state,execution_status,active,seat_reserved,last_verified_at)\n                VALUES (%s,'external-running','external@example.test',TRUE,'accepted',\n                        'joined','running',TRUE,TRUE,%s) RETURNING *\n            ", (fixture_team['id'], fixture_at))
    return invitation
