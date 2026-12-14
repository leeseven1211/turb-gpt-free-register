"""Team 读取用例的有限实体建数。"""
from psycopg import sql
from psycopg.rows import dict_row
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def _insert(table, values, returning="id"):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(
            sql.SQL("INSERT INTO {} ({}) VALUES ({}) RETURNING {}").format(
                sql.Identifier(postgres.schema_name(), table),
                sql.SQL(",").join(map(sql.Identifier, values)),
                sql.SQL(",").join(sql.Placeholder() for _ in values),
                sql.Identifier(returning),
            ), list(values.values()),
        )
        return cur.fetchone()[returning]


def create_workspace(values):
    return _insert('team_workspaces', values)


def create_member(values):
    return _insert('team_members', values)


def create_invitation(values):
    return _insert('team_invitations', values)


def create_join_request(values):
    return _insert('team_join_requests', values)


def create_ownership(values):
    return _insert('team_account_ownership', values, "account_id")
