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


class TeamStorageReadsTestsCases1:
    def test_invitation_detail_and_list_resolve_later_imported_unique_account_without_writing(self):
        invitation_id = team_read_seed.create_invitation({
            "team_id": self.team, "target_key": "external-reader-2", "account_id": None,
            "email_snapshot": " READER-2@example.test ", "invitation_state": "pending",
        })
        observed_2_0, observed_2_2, observed_2_4, observed_2_6 = storage_reads_dbfacts1_more.facts_invitation_detail_and_list_resolve_later_imported_unique_account_without_writing_2(self.accounts, self.team, invitation_id)
        self.assertEqual(observed_2_0, self.accounts[2])
        self.assertEqual(observed_2_2, 'reader-2@example.test')
        self.assertEqual(observed_2_4, self.accounts[2])
        self.assertIsNone(observed_2_6)


    def test_team_reads_use_saved_counts_and_distinct_active_targets(self):
        self.invitation(2, execution_status="running")
        self.invitation(3, execution_status="failed", invitation_state="unconfirmed")
        self.invitation(4, execution_status="waiting")
        self.invitation(5, execution_status="queued", active=False)
        listing, row = storage_reads_dbfacts1_more.facts_team_reads_use_saved_counts_and_distinct_active_targets_3(self.team)
        self.assertEqual((row["confirmed_member_count"], row["pending_invite_count"]), (7, 3))
        self.assertEqual(row["processing_count"], 2)
        self.assertEqual(row["manager_email"], "reader-0@example.test")
        self.assertTrue(row["manager_archived"])
        self.assertEqual(listing["total"], 2)
        self.assertEqual(listing["items"][0]["id"], self.other)
        self.assertIsNone(listing["items"][0]["confirmed_member_count"])
        self.assertNotIn("data", row)


    def test_team_filters_facets_and_empty_page_share_full_scope(self):
        result = self.reads.list_teams({
            "role": "owner", "q": "第一", "page": 8, "page_size": 1, "include_facets": True,
        })
        self.assertEqual(result["items"], [])
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["facets"]["role"], [{"value": "owner", "count": 1}])
        exact = self.reads.list_teams({"manager_account_id": str(self.accounts[1])})
        self.assertEqual([row["id"] for row in exact["items"]], [self.other])


    def test_processing_changes_advance_team_list_revision(self):
        query = {"manager_account_id": str(self.accounts[0])}
        before = self.reads.list_teams(query)
        self.invitation(2, execution_status="running")
        after = self.reads.list_teams(query)
        self.assertEqual(before["items"][0]["processing_count"], 0)
        self.assertEqual(after["items"][0]["processing_count"], 1)
        self.assertNotEqual(before["revision"], after["revision"])


    def test_finishing_older_active_target_advances_revision(self):
        first = self.invitation(2, execution_status="running")
        self.invitation(3, execution_status="running")
        query = {"manager_account_id": str(self.accounts[0])}
        before = self.reads.list_teams(query)
        storage_reads_dbfacts1.facts_finishing_older_active_target_advances_revision_5(first)
        after = self.reads.list_teams(query)
        self.assertEqual(before["items"][0]["processing_count"], 2)
        self.assertEqual(after["items"][0]["processing_count"], 1)
        self.assertNotEqual(before["revision"], after["revision"])


    def test_member_defaults_and_link_filters_preserve_unlinked_remote_facts(self):
        joined = self.member(2, role="member")
        self.member(3, state="left")
        external = team_read_seed.create_member({
            "team_id": self.team, "identity_key": "user:external",
            "email": "external@example.test", "membership_state": "joined",
        })
        result = storage_reads_dbfacts1_more.facts_member_defaults_and_link_filters_preserve_unlinked_remote_facts_4(self.team)
        self.assertEqual([row["id"] for row in result["items"]], [joined, external])
        self.assertEqual(result["facets"]["linked"], [
            {"value": "linked", "count": 1}, {"value": "unlinked", "count": 1},
        ])
        self.assertIsNone(result["items"][1]["account_email"])
        filtered = self.reads.list_members(self.team, {"linked": "linked", "q": "reader-2"})
        self.assertEqual(filtered["items"][0]["account_email"], "reader-2@example.test")
        self.assertNotIn("access_token", filtered["items"][0])


    def test_list_and_facets_use_one_snapshot_during_concurrent_member_insert(self):
        self.member(2, role="member")

        result = storage_reads_dbfacts1_more.facts_list_and_facets_use_one_snapshot_during_concurrent_member_insert_5(self.team, self.accounts[3])
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["facets"]["role"], [{"value": "member", "count": 1}])
        self.assertEqual(self.reads.list_members(self.team)["total"], 2)


    def test_invitation_request_filter_does_not_duplicate_or_escape_team(self):
        first = self.invitation(2, invitation_state="pending", execution_status="waiting")
        self.invitation(3, invitation_state="expired", execution_status="failed")
        foreign = self.invitation(4, team=self.other, invitation_state="pending")
        request = team_read_seed.create_join_request({
            "team_id": self.team, "requested_count": 2, "unique_count": 2,
        })
        storage_reads_dbfacts1.facts_invitation_request_filter_does_not_duplicate_or_escape_team_8(first, request)
        observed_6_0, observed_6_1, result = storage_reads_dbfacts1_more.facts_invitation_request_filter_does_not_duplicate_or_escape_team_6(first, self.team, foreign, request)
        self.assertIsNone(observed_6_0)
        self.assertEqual(observed_6_1, first)
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["facets"]["invitation_state"], [{"value": "pending", "count": 1}])


    def test_batch_states_include_all_local_ownership_sources_without_secrets(self):
        self.member(2)
        self.member(2, team=self.other)
        pending = self.invitation(3, invitation_state="pending", execution_status="failed")
        active = self.invitation(4, execution_status="running", seat_reserved=True)
        self.invitation(5, team=self.other, invitation_state="pending", execution_status="none")
        unknown = self.invitation(6, invitation_state="unconfirmed", execution_status="failed")
        storage_reads_dbfacts1.facts_batch_states_include_all_local_ownership_sources_without_secrets_10(self.accounts, self.team, unknown)
        states = storage_reads_dbfacts1_more.facts_batch_states_include_all_local_ownership_sources_without_secrets_7(self.accounts, self.team)
        self.assertEqual(len(states), 10)
        self.assertEqual(states[self.accounts[1]]["other_teams"][0]["id"], str(self.other))
        self.assertTrue(states[self.accounts[2]]["already_member"])
        self.assertEqual(len(states[self.accounts[2]]["other_teams"]), 1)
        self.assertEqual(states[self.accounts[3]]["invitation"]["id"], pending)
        self.assertIsNone(states[self.accounts[3]]["active_invitation"])
        self.assertEqual(states[self.accounts[4]]["active_invitation"]["id"], active)
        self.assertTrue(states[self.accounts[4]]["reservation_active"])
        self.assertEqual(states[self.accounts[5]]["other_teams"][0]["id"], str(self.other))
        self.assertTrue(states[self.accounts[6]]["has_owner"])
        self.assertEqual(states[self.accounts[2]]["auth_capability"], "available")
        self.assertEqual(states[self.accounts[7]]["auth_capability"], "unknown")
        self.assertNotIn("access_token", states[self.accounts[2]])
        self.assertNotIn("chatgpt_session", states[self.accounts[2]])
        self.assertNotIn("extra_json", states[self.accounts[2]])


    def test_email_failure_is_separate_from_account_unavailability(self):
        team_registration_records.update_account( self.accounts[2], {"email_invalid": True})
        team_registration_records.update_account( self.accounts[3], {"email_invalid": True})
        team_registration_records.update_account( self.accounts[4], {"account_status": "deactivated"})
        states = self.reads.get_account_states(self.team, self.accounts)
        self.assertFalse(states[self.accounts[2]]["account_unavailable"])
        self.assertEqual(states[self.accounts[2]]["email_status"], "invalid")
        self.assertEqual(states[self.accounts[2]]["auth_capability"], "available")
        self.assertEqual(states[self.accounts[3]]["auth_capability"], "missing")
        self.assertTrue(states[self.accounts[4]]["account_unavailable"])


    def test_membership_enrichment_only_returns_confirmed_deduplicated_relations(self):
        self.member(2, role="member")
        self.member(2, team=self.other, role="admin")
        self.member(3, state="left")
        memberships = storage_reads_dbfacts1_more.facts_membership_enrichment_only_returns_confirmed_deduplicated_relations_8(self.accounts)
        self.assertNotIn(self.accounts[3], memberships)
        self.assertNotIn(self.accounts[0], memberships)
        self.assertEqual([row["team_id"] for row in memberships[self.accounts[2]]],
                         [str(self.team), str(self.other)])
        self.assertEqual(set(memberships[self.accounts[2]][0]), {
            "team_id", "workspace_id", "name", "display_name", "role",
            "membership_state", "last_verified_at",
        })


    def test_later_imported_account_recognizes_other_team_remote_pending_invitation(self):
        team_read_seed.create_invitation({
            "team_id": self.other, "target_key": "remote:later-imported",
            "remote_invitation_id": "remote-later-imported",
            "email_snapshot": " LATER-IMPORTED@example.test ", "invitation_state": "pending",
            "execution_status": "none", "active": False,
        })
        imported = team_registration_records.seed_accounts( [{
            "email": "later-imported@example.test", "created_at": "2026-11-27",
            "updated_at": "2026-11-27",
        }])[0]
        state = storage_reads_dbfacts1_more.facts_later_imported_account_recognizes_other_team_remote_pending_invitation_9(self.team, imported)
        self.assertTrue(state["has_owner"])
        self.assertEqual([item["id"] for item in state["other_teams"]], [str(self.other)])


    def test_later_imported_account_can_resume_same_team_unlinked_invitation(self):
        invitation = team_read_seed.create_invitation({
            "team_id": self.team, "target_key": "remote:resume-later",
            "remote_invitation_id": "remote-resume-later", "email_snapshot": "resume-later@example.test",
            "invitation_state": "pending", "execution_status": "failed", "active": False,
        })
        imported = team_registration_records.seed_accounts( [{
            "email": "RESUME-LATER@example.test", "created_at": "2026-11-27",
            "updated_at": "2026-11-27",
        }])[0]
        state = storage_reads_dbfacts1_more.facts_later_imported_account_can_resume_same_team_unlinked_invitation_10(self.team, imported)
        self.assertTrue(state["has_owner"])
        self.assertEqual(state["invitation"]["id"], invitation)
        self.assertEqual(state["invitation"]["account_id"], imported)
        self.assertEqual(state["invitation"]["invitation_state"], "pending")
        self.assertIsNone(state["active_invitation"])
        self.assertEqual(state["other_teams"], [])
        observed_15_0 = storage_reads_dbfacts1.facts_later_imported_account_can_resume_same_team_unlinked_invitation_15(invitation)
        self.assertIsNone(observed_15_0)


    def test_email_fallback_does_not_pick_ambiguous_or_replace_linked_identity(self):
        duplicates = team_registration_records.seed_accounts( [
            {"email": email, "created_at": "2026-11-27", "updated_at": "2026-11-27"}
            for email in ("duplicate@example.test", " DUPLICATE@example.test ")
        ])
        team_read_seed.create_invitation({
            "team_id": self.other, "target_key": "remote:duplicate",
            "email_snapshot": "duplicate@example.test", "invitation_state": "pending",
            "execution_status": "none", "active": False,
        })
        self.invitation(2, team=self.other, email_snapshot="reader-3@example.test",
                        invitation_state="pending", execution_status="none", active=False)
        self.member(4, team=self.other, email="reader-5@example.test")
        states = storage_reads_dbfacts1_more.facts_email_fallback_does_not_pick_ambiguous_or_replace_linked_identity_11(duplicates, self.accounts, self.team)
        self.assertFalse(states[duplicates[0]]["has_owner"])
        self.assertFalse(states[self.accounts[3]]["has_owner"])
        self.assertFalse(states[self.accounts[5]]["has_owner"])
        self.assertTrue(states[self.accounts[2]]["has_owner"])
        self.assertTrue(states[self.accounts[4]]["has_owner"])
