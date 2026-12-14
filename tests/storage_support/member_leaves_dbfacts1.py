"""固定场景的数据准备与独立观测；不接收 SQL、表身份或连接。"""
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def facts_member_uses_own_account_when_manager_is_deactivated_and_releases_ownership_1(fixture_accounts):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) FROM {postgres.qualified('team_account_ownership')} WHERE account_id=%s", (fixture_accounts[1],))

        observed_1_1 = cur.fetchone()[0]
    return observed_1_1


def facts_other_manager_revision_change_does_not_block_member_self_leave_2(fixture_accounts, team):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('team_workspaces')} SET manager_revision=manager_revision+1,manager_account_id=%s WHERE id=%s", (fixture_accounts[3], team['id']))


def facts_pending_invitation_preserves_occupancy_but_does_not_block_remote_leave_3(fixture_accounts, team):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('team_invitations')} (team_id,target_key,account_id,email_snapshot,invitation_state,execution_status,active) VALUES (%s,%s,%s,%s,'pending','success',FALSE)", (team['id'], f'account:{fixture_accounts[1]}', fixture_accounts[1], 'execution-1@example.test'))
