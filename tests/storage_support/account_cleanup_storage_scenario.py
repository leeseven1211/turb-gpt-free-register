"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def team_and_non_team_views_keep_email_matched_members_in_their_scope_database_9(manager):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {postgres.qualified('team_workspaces')}
            (workspace_id,name,manager_account_id) VALUES ('cleanup-team','清理范围测试',%s)
            RETURNING id""", (manager,))
        team_id = cur.fetchone()[0]
        for index in (2, 3):
            email = f"cleanup-{index}@example.test"
            cur.execute(f"""INSERT INTO {postgres.qualified('team_members')}
                (team_id,identity_key,email,role,membership_state,last_verified_at)
                VALUES (%s,%s,%s,'member','joined',now())""", (team_id, f"email:{email}", email))
