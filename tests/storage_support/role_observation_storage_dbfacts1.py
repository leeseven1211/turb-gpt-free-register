"""固定场景的数据准备与独立观测；不接收 SQL、表身份或连接。"""
from core.storage import postgres
from core.storage.teams import repository
from tests.storage_support.isolation import require_isolated


def facts_setUp_1(fixture_accounts):
    require_isolated()
    with repository.transaction() as conn:
        fixture_team = repository._one(conn, f"""\n                INSERT INTO {repository.table('team_workspaces')}\n                    (workspace_id,manager_account_id,role,confirmed_member_count,\n                     last_sync_status,permissions)\n                VALUES ('test-workspace',%s,'owner',5,'success',\n                        '{{"can_manage":true}}'::jsonb) RETURNING *\n            """, (fixture_accounts[0],))
        fixture_member = repository._one(conn, f"\n                INSERT INTO {repository.table('team_members')}\n                    (team_id,identity_key,remote_user_id,account_id,role,membership_state)\n                VALUES (%s,'user:test','remote-test',%s,'member','joined') RETURNING *\n            ", (fixture_team['id'], fixture_accounts[1]))
    return fixture_member, fixture_team


def facts_older_observation_does_not_overwrite_newer_availability_2(fixture_team):
    require_isolated()
    with postgres.connect() as conn:
        team = repository.get_team(fixture_team['id'], conn=conn)
    return team
