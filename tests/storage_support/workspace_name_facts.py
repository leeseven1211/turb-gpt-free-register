"""工作区名称投影的固定 Team 建数。"""

from core.storage import postgres, records
from core.storage.teams import schema
from tests.storage_support.isolation import require_isolated


def seed_team_workspace_names(manager):
    require_isolated()
    schema.init()
    table = postgres.qualified("team_workspaces")
    with records.transaction() as connection, connection.cursor() as cursor:
        cursor.execute(
            f"INSERT INTO {table} (workspace_id, manager_account_id, name, display_name) "
            "VALUES (%s, %s, %s, %s), (%s, %s, %s, %s)",
            ("known-team", manager, "远端团队名称", "本地备注", "missing-team-name", manager, None, "仅有本地备注"),
        )
