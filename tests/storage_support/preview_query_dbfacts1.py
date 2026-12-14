"""固定场景的数据准备与独立观测；不接收 SQL、表身份或连接。"""
from psycopg.rows import dict_row
from core.storage import postgres, records
from tests.storage_support.isolation import require_isolated


def facts_setUp_3():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {postgres.qualified(records.ACCOUNTS.name)}\n                    (email,created_at,updated_at,data)\n                    SELECT 'preview-'||n||'@example.test','2026-11-27','2026-11-27',\n                           '{{"access_token":"合成认证投影"}}'::jsonb\n                    FROM generate_series(0,23) n ORDER BY n RETURNING id""")
        fixture_accounts = [row['id'] for row in cur.fetchall()]
    return fixture_accounts


def facts_snapshot_returns_team_summary_and_existing_capacity_union_in_one_select_7(fixture_team):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('team_workspaces')} SET members_complete=TRUE,invitations_complete=TRUE,purchased_seats=10,planned_member_limit=8,snapshot_sequence=7,last_synced_at=now() WHERE id=%s", (fixture_team,))
