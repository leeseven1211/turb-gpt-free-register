"""按场景拆分的回归用例；由原测试类组合并收集。"""
from __future__ import annotations
import importlib
import importlib.util
from contextlib import contextmanager
from core.storage.teams import schema
from tests.support_pg import PostgresTestCase
from tests.storage_support import team_registration_records
from tests.storage_support import storage_reads_dbfacts1
from tests.storage_support import storage_reads_dbfacts1_more
from tests.storage_support import team_read_seed


class TeamReadsLegacyTestsCases1:
    def test_membership_enrichment_does_not_create_missing_tables(self):
        reads = self.load_reads()
        observed_1_0, observed_1_2, observed_1_3 = storage_reads_dbfacts1.facts_membership_enrichment_does_not_create_missing_tables_1(self.schema)
        self.assertEqual(observed_1_0, {})
        self.assertEqual(observed_1_2, observed_1_3)


    def test_missing_team_tables_return_classified_unavailability(self):
        reads = self.load_reads()
        from core.teams.errors import TeamError

        for method, args in (
            (reads.get_team, (1,)),
            (reads.list_teams, ()),
            (reads.list_members, (1,)),
            (reads.list_invitations, (1,)),
            (reads.get_invitation, (1, 2)),
            (reads.get_account_states, (1, [2])),
        ):
            with self.subTest(method=method.__name__):
                with self.assertRaises(TeamError) as raised:
                    method(*args)
                self.assertEqual(raised.exception.code, "team_store_unavailable")
                self.assertEqual(raised.exception.status, 503)
                self.assertTrue(raised.exception.retryable)
