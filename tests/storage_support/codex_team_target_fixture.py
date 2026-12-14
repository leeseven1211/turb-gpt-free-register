"""Codex 授权目标使用的固定 Team 成员关系。"""
from core.storage import postgres
from tests.storage_support.isolation import require_isolated
from tests.storage_support.integration_lifecycle import initialize_team_schema


def create_confirmed_team_target(account_id):
    require_isolated()
    initialize_team_schema()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO {postgres.qualified('team_workspaces')}"
            "(workspace_id,name,manager_account_id) VALUES ('team-second','测试团队',%s) RETURNING id",
            (account_id,),
        )
        team_id = cur.fetchone()[0]
        cur.execute(
            f"INSERT INTO {postgres.qualified('team_members')}"
            "(team_id,account_id,identity_key,role,membership_state,last_verified_at)"
            " VALUES (%s,%s,%s,'member','joined',now())",
            (team_id, account_id, str(account_id)),
        )
    return team_id
