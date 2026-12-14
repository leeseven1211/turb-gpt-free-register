"""Team 管理账号变更竞态的固定数据库准备。"""
from core.storage.teams import repository
from tests.storage_support.isolation import require_isolated


def replace_manager(team_id, account_id):
    require_isolated()
    with repository.transaction() as conn:
        conn.execute(f"UPDATE {repository.table('team_workspaces')} "
                     "SET manager_account_id=%s,manager_revision=2 WHERE id=%s", (account_id, team_id))
