"""固定场景的数据准备与独立观测；不接收 SQL、表身份或连接。"""
from core.storage.teams import reads
from psycopg.rows import dict_row
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def facts_membership_enrichment_does_not_create_missing_tables_1(fixture_schema):
    require_isolated(fixture_schema)
    with postgres.connect(row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute('SET TRANSACTION READ ONLY')
            cur.execute('SELECT tablename FROM pg_tables WHERE schemaname=%s ORDER BY tablename', (fixture_schema,))
            before = cur.fetchall()
        observed_1_0 = reads.get_account_memberships([1, 2], conn=conn)

        with conn.cursor() as cur:
            cur.execute('SELECT tablename FROM pg_tables WHERE schemaname=%s ORDER BY tablename', (fixture_schema,))
            observed_1_2 = cur.fetchall()
            observed_1_3 = before
    return (observed_1_0, observed_1_2, observed_1_3)


def facts_finishing_older_active_target_advances_revision_5(first):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('team_invitations')} SET execution_status='success',active=FALSE,updated_at=now() WHERE id=%s", (first,))


def facts_invitation_request_filter_does_not_duplicate_or_escape_team_8(first, request):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        for ordinal in (0, 1):
            cur.execute(f"INSERT INTO {postgres.qualified('team_join_request_items')} (request_id,ordinal,invitation_id) VALUES (%s,%s,%s)", (request, ordinal, first))


def facts_batch_states_include_all_local_ownership_sources_without_secrets_10(fixture_accounts, fixture_team, unknown):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('team_account_ownership')} (account_id,team_id,kind,invitation_id) VALUES (%s,%s,%s,%s)", (fixture_accounts[6], fixture_team, 'join_intent', unknown))


def facts_later_imported_account_can_resume_same_team_unlinked_invitation_15(invitation):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT account_id FROM {postgres.qualified('team_invitations')} WHERE id=%s", (invitation,))
        observed_15_0 = cur.fetchone()[0]
    return observed_15_0


def facts_large_target_window_uses_set_queries_with_bounded_statement_time_18():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('registered_accounts')} (email,created_at,updated_at) SELECT 'window-'||n||'@example.test','2026-11-27','2026-11-27' FROM generate_series(1,10000) n RETURNING id")
        imported = [row[0] for row in cur.fetchall()]
        cur.execute(f"ANALYZE {postgres.qualified('registered_accounts')}")
    return imported


def facts_read_revision_changes_when_fallback_resolves_a_different_account_id_21(fixture_accounts):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"DELETE FROM {postgres.qualified('registered_accounts')} WHERE id=%s", (fixture_accounts[2],))
        cur.execute(f"INSERT INTO {postgres.qualified('registered_accounts')} (email,created_at,updated_at) VALUES ('reader-2@example.test','2026-11-27','2026-11-27') RETURNING id")
        replacement = cur.fetchone()[0]
    return replacement
