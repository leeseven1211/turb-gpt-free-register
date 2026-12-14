"""固定场景的数据准备与独立观测；不接收 SQL、表身份或连接。"""
from tests.storage_support import team_read_seed
from core.storage.teams import reads as fixture_reads
from psycopg.rows import dict_row
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def facts_invitation_detail_and_list_resolve_later_imported_unique_account_without_writing_2(fixture_accounts, fixture_team, invitation_id):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute('SET TRANSACTION READ ONLY')
        detail = fixture_reads.get_invitation(fixture_team, invitation_id, conn=conn)
        listing = fixture_reads.list_invitations(fixture_team, conn=conn)
        observed_2_0 = detail['account_id']

        observed_2_2 = detail['account_email']

        observed_2_4 = listing['items'][0]['account_id']

        with conn.cursor() as cur:
            cur.execute(f"SELECT account_id FROM {postgres.qualified('team_invitations')} WHERE id=%s", (invitation_id,))
            observed_2_6 = cur.fetchone()['account_id']
    return (observed_2_0, observed_2_2, observed_2_4, observed_2_6)


def facts_team_reads_use_saved_counts_and_distinct_active_targets_3(fixture_team):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute('SET TRANSACTION READ ONLY')
        row = fixture_reads.get_team(fixture_team, conn=conn)
        listing = fixture_reads.list_teams({'page_size': 1}, conn=conn)
    return listing, row


def facts_member_defaults_and_link_filters_preserve_unlinked_remote_facts_4(fixture_team):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute('SET TRANSACTION READ ONLY')
        result = fixture_reads.list_members(fixture_team, {'include_facets': True}, conn=conn)
    return result


def facts_list_and_facets_use_one_snapshot_during_concurrent_member_insert_5(fixture_team, account_id):
    class ObservedCursor:
        def __init__(self, inner, after_read):
            self.inner, self.after_read = inner, after_read

        def __enter__(self):
            self.inner.__enter__()
            return self

        def __exit__(self, *args):
            return self.inner.__exit__(*args)

        def execute(self, *args, **kwargs):
            return self.inner.execute(*args, **kwargs)

        def fetchall(self):
            rows = self.inner.fetchall()
            self.after_read()
            return rows

    class ObservedConnection:
        inserted = False

        def __init__(self, inner):
            self.inner = inner

        def after_read(self):
            if not self.inserted:
                self.inserted = True
                team_read_seed.create_member({"team_id": fixture_team, "identity_key": "user:3", "account_id": account_id, "email": "reader-3@example.test", "membership_state": "joined", "role": "admin"})

        def cursor(self, *args, **kwargs):
            return ObservedCursor(self.inner.cursor(*args, **kwargs), self.after_read)

    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute('SET TRANSACTION READ ONLY')
        result = fixture_reads.list_members(fixture_team, {'include_facets': True}, conn=ObservedConnection(conn))
    return result


def facts_invitation_request_filter_does_not_duplicate_or_escape_team_6(first, fixture_team, foreign, request):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute('SET TRANSACTION READ ONLY')
        result = fixture_reads.list_invitations(fixture_team, {'join_request_id': str(request), 'include_facets': True}, conn=conn)
        observed_6_0 = fixture_reads.get_invitation(fixture_team, foreign, conn=conn)
        observed_6_1 = fixture_reads.get_invitation(fixture_team, first, conn=conn)['id']

    return (observed_6_0, observed_6_1, result)


def facts_batch_states_include_all_local_ownership_sources_without_secrets_7(fixture_accounts, fixture_team):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute('SET TRANSACTION READ ONLY')
        states = fixture_reads.get_account_states(fixture_team, fixture_accounts + [999999, fixture_accounts[2]], conn=conn)
    return states


def facts_membership_enrichment_only_returns_confirmed_deduplicated_relations_8(fixture_accounts):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute('SET TRANSACTION READ ONLY')
        memberships = fixture_reads.get_account_memberships(fixture_accounts + [999999], conn=conn)
    return memberships


def facts_later_imported_account_recognizes_other_team_remote_pending_invitation_9(fixture_team, imported):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute('SET TRANSACTION READ ONLY')
        state = fixture_reads.get_account_states(fixture_team, [imported], conn=conn)[imported]
    return state


def facts_later_imported_account_can_resume_same_team_unlinked_invitation_10(fixture_team, imported):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute('SET TRANSACTION READ ONLY')
        state = fixture_reads.get_account_states(fixture_team, [imported], conn=conn)[imported]
    return state


def facts_email_fallback_does_not_pick_ambiguous_or_replace_linked_identity_11(duplicates, fixture_accounts, fixture_team):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute('SET TRANSACTION READ ONLY')
        states = fixture_reads.get_account_states(fixture_team, [duplicates[0], fixture_accounts[2], fixture_accounts[3], fixture_accounts[4], fixture_accounts[5]], conn=conn)
    return states


def facts_later_imported_account_recognizes_joined_remote_member_in_state_and_enrichment_12(fixture_team, imported):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute('SET TRANSACTION READ ONLY')
        state = fixture_reads.get_account_states(fixture_team, [imported], conn=conn)[imported]
        memberships = fixture_reads.get_account_memberships([imported], conn=conn)
    return memberships, state


def facts_large_target_window_uses_set_queries_with_bounded_statement_time_13(fixture_team, imported):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute('SET TRANSACTION READ ONLY')
        conn.execute("SET LOCAL statement_timeout='1500ms'")
        states = fixture_reads.get_account_states(fixture_team, imported[:1000], conn=conn)
        memberships = fixture_reads.get_account_memberships(imported[:1000], conn=conn)
    return memberships, states


def facts_member_link_filter_and_facet_use_resolved_unique_account_14(fixture_team):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute('SET TRANSACTION READ ONLY')
        listing = fixture_reads.list_members(fixture_team, {'include_facets': True}, conn=conn)
        filtered = fixture_reads.list_members(fixture_team, {'linked': 'linked'}, conn=conn)
    return filtered, listing


def facts_already_occupied_aggregates_pending_and_joined_without_a_local_reservation_15(fixture_accounts, fixture_team):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute('SET TRANSACTION READ ONLY')
        states = fixture_reads.get_account_states(fixture_team, [fixture_accounts[2], fixture_accounts[3], fixture_accounts[4]], conn=conn)
    return states
