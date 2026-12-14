"""固定场景的数据准备与独立观测；不接收 SQL、表身份或连接。"""
from core.storage import postgres
from tests.storage_support.isolation import require_isolated
from core.storage import postgres
from psycopg.rows import dict_row


def facts_upgrade_preserves_managed_invites_and_marks_unlinked_invites_external_1(fixture_manager_id, team_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"ALTER TABLE {postgres.qualified('team_invitations')} DROP COLUMN IF EXISTS invite_only")
        cur.execute(f"DELETE FROM {postgres.qualified('team_schema_migrations')} WHERE version=2")
        cur.execute(f"INSERT INTO {postgres.qualified('team_invitations')}(team_id,target_key,email_snapshot,account_id) VALUES (%s,'email:friend','friend@example.test',NULL),(%s,'account:manager','manager@example.test',%s)", (team_id, team_id, fixture_manager_id))


def facts_upgrade_preserves_managed_invites_and_marks_unlinked_invites_external_2(team_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT target_key,invite_only FROM {postgres.qualified('team_invitations')} ORDER BY target_key")
        observed_2_0 = cur.fetchall()
        observed_2_1 = [('account:manager', False), ('email:friend', True)]
        cur.execute(f"INSERT INTO {postgres.qualified('team_invitations')}(team_id,target_key,email_snapshot,account_id) VALUES (%s,'email:new','new@example.test',NULL) RETURNING invite_only", (team_id,))
        observed_2_2 = cur.fetchone()[0]
    return observed_2_0, observed_2_1, observed_2_2
