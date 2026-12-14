"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def create_target_team(manager_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO {postgres.qualified('team_workspaces')}"
            "(workspace_id,name,manager_account_id) VALUES (%s,%s,%s) RETURNING id",
            ("team-second", "目标团队", manager_id),
        )
        team_id = cur.fetchone()[0]
    return team_id


def join_target_team(account_id, role, state, team_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO {postgres.qualified('team_members')}"
            "(team_id,account_id,identity_key,role,membership_state,last_verified_at)"
            " VALUES (%s,%s,%s,%s,%s,now())",
            (team_id, account_id, str(account_id), role, state),
        )


def create_conflicting_team(manager_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO {postgres.qualified('team_workspaces')}"
            "(workspace_id,name,manager_account_id) VALUES (%s,%s,%s) RETURNING id",
            ("another-team", "另一团队", manager_id),
        )
        other_team = cur.fetchone()[0]
    return other_team
