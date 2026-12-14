"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def setUp_database_6(fixture_ids):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {postgres.qualified('team_workspaces')}
            (workspace_id,name,display_name,manager_account_id) VALUES
            ('scope-workspace-a','远端名称','本地备注',%s),
            ('scope-workspace-b','另一团队',NULL,%s) RETURNING id""", (fixture_ids[5], fixture_ids[5]))
        fixture_teams = [row[0] for row in cur.fetchall()]
        for team_id, account_id, state in (
            (fixture_teams[0], fixture_ids[1], "joined"), (fixture_teams[1], fixture_ids[1], "joined"),
            (fixture_teams[0], fixture_ids[2], "joined"), (fixture_teams[0], fixture_ids[3], "unconfirmed"),
            (fixture_teams[0], fixture_ids[4], "left"),
        ):
            cur.execute(f"""INSERT INTO {postgres.qualified('team_members')}
                (team_id,account_id,identity_key,role,membership_state,last_verified_at)
                VALUES (%s,%s,%s,'member',%s,now())""", (team_id, account_id, str(account_id), state))
    return fixture_teams


def final_confirmed_membership_leaving_updates_scope_and_clears_status_database_2(fixture_ids):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('team_members')} SET membership_state='left' WHERE account_id=%s",
                    (fixture_ids[1],))


def later_imported_pending_identity_stays_non_team_database_1(fixture_teams):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {postgres.qualified('team_members')}
            (team_id,identity_key,email,role,membership_state)
            VALUES (%s,'remote:scope-pending',' SCOPE-PENDING@example.test ','member','unconfirmed')""",
                    (fixture_teams[0],))
        cur.execute(f"""INSERT INTO {postgres.qualified('team_invitations')}
            (team_id,target_key,email_snapshot,invitation_state)
            VALUES (%s,'remote:scope-pending','scope-pending@example.test','pending')""",
                    (fixture_teams[0],))


def ambiguous_email_is_not_inferred_when_duplicate_is_archived_and_outside_query_database_2(fixture_teams):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {postgres.qualified('team_members')}
            (team_id,identity_key,email,role,membership_state)
            VALUES (%s,'remote:scope-duplicate','scope-duplicate@example.test','member','joined')""",
                    (fixture_teams[0],))


def saved_account_link_wins_over_changed_remote_email_database_1(fixture_ids, fixture_teams):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {postgres.qualified('team_members')}
            (team_id,account_id,identity_key,email,role,membership_state)
            VALUES (%s,%s,'remote:scope-linked','scope-unassigned@example.test','member','joined')""",
                    (fixture_teams[0], fixture_ids[4]))


def query_selection_keeps_joined_accounts_when_later_membership_changes_database_10():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('team_members')} SET membership_state='left'")


def create_later_joined_member(team_id):
    require_isolated()
    with postgres.connect() as connection, connection.cursor() as cursor:
        cursor.execute(f"""INSERT INTO {postgres.qualified('team_members')}
            (team_id,identity_key,email,role,membership_state,last_verified_at)
            VALUES (%s,'remote:scope-later',' SCOPE-LATER@example.test ','owner','joined',now())
            RETURNING id""", (team_id,))
        return cursor.fetchone()[0]


def queried_accounts_and_member_link(spec, member_id):
    require_isolated()
    from core.storage.accounts import query as compiler

    where, values = compiler.compile_query(spec)
    with postgres.connect() as connection, connection.cursor() as cursor:
        cursor.execute(f"""SELECT a.id FROM {postgres.qualified('registered_accounts')} a
            WHERE {where} ORDER BY a.id DESC""", values)
        account_ids = [row[0] for row in cursor.fetchall()]
        cursor.execute(f"SELECT account_id FROM {postgres.qualified('team_members')} WHERE id=%s", (member_id,))
        return account_ids, cursor.fetchone()[0]


def freeze_team_account_query(selection_id, spec):
    """按原账号查询编译器冻结 Team 名单，SQL 不离开隔离夹具。"""
    require_isolated()
    from core.storage.accounts import query as compiler
    from core.storage.operations import bulk
    where, values = compiler.compile_query(spec)
    return bulk.freeze_selection(selection_id, where_sql=where, params=values)
