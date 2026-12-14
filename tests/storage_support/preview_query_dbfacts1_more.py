"""固定场景的数据准备与独立观测；不接收 SQL、表身份或连接。"""
from core.storage.teams import preview as fixture_preview
from unittest.mock import patch
import psycopg
from psycopg.rows import dict_row
from core.storage import postgres
from core.storage.teams import reads, repository
from tests.storage_support.isolation import require_isolated
from tests.storage_support import preview_query_observer5
from tests.storage_support import preview_query_observer6


def facts_assert_matches_domain_3(expected, fixture_team, ids):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute('SET TRANSACTION READ ONLY')
        result = fixture_preview.summary(fixture_team, ids, expected, conn=conn)
        states = reads.get_account_states(fixture_team, ids, conn=conn)
    return result, states


def facts_hundred_thousand_targets_and_out_of_bigint_reference_use_one_select_4(fixture_team, ids, statements):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute('SET TRANSACTION READ ONLY')
        with preview_query_observer5.observe_observed(statements):
            result = fixture_preview.summary(fixture_team, ids, conn=conn)
    return result


def facts_empty_targets_return_one_zero_summary_5(fixture_team):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute('SET TRANSACTION READ ONLY')
        result = fixture_preview.summary(fixture_team, [], conn=conn)
    return result


def facts_snapshot_returns_team_summary_and_existing_capacity_union_in_one_select_6(fixture_team, ids, statements):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute('SET TRANSACTION READ ONLY')
        with preview_query_observer6.observe_observed(statements):
            result = fixture_preview.snapshot(fixture_team, ids, conn=conn)
        expected = fixture_preview.summary(fixture_team, ids, conn=conn)
        facts = repository.get_capacity(fixture_team, conn=conn)
    return expected, facts, result


def facts_snapshot_incomplete_evidence_keeps_occupied_unknown_and_additional_integer_7(fixture_accounts, fixture_team):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute('SET TRANSACTION READ ONLY')
        result = fixture_preview.snapshot(fixture_team, [str(fixture_accounts[3])], conn=conn)
    return result


def missing_summary():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        conn.execute("SET TRANSACTION READ ONLY")
        return fixture_preview.summary(1, ["2"], conn=conn)


def missing_snapshot():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        conn.execute("SET TRANSACTION READ ONLY")
        return fixture_preview.snapshot(1, ["2"], conn=conn)


def nonexistent_snapshot(account_id):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        conn.execute("SET TRANSACTION READ ONLY")
        return fixture_preview.snapshot(99999999, [str(account_id)], conn=conn)
