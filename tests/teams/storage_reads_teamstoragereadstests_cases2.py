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


class TeamStorageReadsTestsCases2:
    def test_later_imported_account_recognizes_joined_remote_member_in_state_and_enrichment(self):
        team_read_seed.create_member({
            "team_id": self.team, "identity_key": "remote:joined-later",
            "remote_user_id": "remote-joined-later", "email": " JOINED-LATER@example.test ",
            "membership_state": "joined", "role": "member",
        })
        imported = team_registration_records.seed_accounts( [{
            "email": "joined-later@example.test", "created_at": "2026-11-27",
            "updated_at": "2026-11-27",
        }])[0]
        memberships, state = storage_reads_dbfacts1_more.facts_later_imported_account_recognizes_joined_remote_member_in_state_and_enrichment_12(self.team, imported)
        self.assertTrue(state["already_member"])
        self.assertTrue(state["has_owner"])
        self.assertEqual([item["team_id"] for item in memberships[imported]], [str(self.team)])


    def test_large_target_window_uses_set_queries_with_bounded_statement_time(self):
        imported = storage_reads_dbfacts1.facts_large_target_window_uses_set_queries_with_bounded_statement_time_18()
        team_read_seed.create_member({
            "team_id": self.team, "identity_key": "remote:large-window",
            "email": "WINDOW-1@example.test", "membership_state": "joined",
        })
        team_read_seed.create_invitation({
            "team_id": self.team, "target_key": "remote:large-window",
            "email_snapshot": "window-2@example.test", "invitation_state": "pending",
            "execution_status": "none", "active": False,
        })
        memberships, states = storage_reads_dbfacts1_more.facts_large_target_window_uses_set_queries_with_bounded_statement_time_13(self.team, imported)
        self.assertEqual(len(states), 1000)
        self.assertTrue(states[imported[0]]["already_member"])
        self.assertEqual(states[imported[1]]["invitation"]["invitation_state"], "pending")
        self.assertEqual(memberships[imported[0]][0]["team_id"], str(self.team))


    def test_member_link_filter_and_facet_use_resolved_unique_account(self):
        linked = team_read_seed.create_member({
            "team_id": self.team, "identity_key": "remote:resolved-link",
            "email": "READER-2@example.test", "membership_state": "joined",
        })
        team_read_seed.create_member({
            "team_id": self.team, "identity_key": "remote:without-link",
            "email": "outside@example.test", "membership_state": "joined",
        })
        filtered, listing = storage_reads_dbfacts1_more.facts_member_link_filter_and_facet_use_resolved_unique_account_14(self.team)
        self.assertEqual([item["id"] for item in filtered["items"]], [linked])
        self.assertEqual(listing["facets"]["linked"], [
            {"value": "linked", "count": 1}, {"value": "unlinked", "count": 1},
        ])


    def test_read_revision_changes_when_fallback_resolves_a_different_account_id(self):
        team_read_seed.create_member({
            "team_id": self.team, "identity_key": "remote:replacement",
            "email": "reader-2@example.test", "membership_state": "joined",
        })
        before = self.reads.list_members(self.team)
        replacement = storage_reads_dbfacts1.facts_read_revision_changes_when_fallback_resolves_a_different_account_id_21(self.accounts)
        after = self.reads.list_members(self.team)
        self.assertEqual(before["items"][0]["account_id"], self.accounts[2])
        self.assertEqual(after["items"][0]["account_id"], replacement)
        self.assertNotEqual(before["revision"], after["revision"])


    def test_already_occupied_aggregates_pending_and_joined_without_a_local_reservation(self):
        older = self.invitation(2, invitation_state="pending", execution_status="failed", active=False)
        team_read_seed.create_invitation({
            "team_id": self.team, "target_key": "remote:expired-newer",
            "email_snapshot": "reader-2@example.test", "invitation_state": "expired",
            "execution_status": "failed", "active": False,
        })
        self.invitation(3, membership_state="joined", execution_status="success", active=False)
        states = storage_reads_dbfacts1_more.facts_already_occupied_aggregates_pending_and_joined_without_a_local_reservation_15(self.accounts, self.team)
        self.assertNotEqual(states[self.accounts[2]]["invitation"]["id"], older)
        for account_id in (self.accounts[2], self.accounts[3]):
            self.assertTrue(states[account_id].get("already_occupied"))
            self.assertFalse(states[account_id]["reservation_active"])
        self.assertFalse(states[self.accounts[4]].get("already_occupied"))
