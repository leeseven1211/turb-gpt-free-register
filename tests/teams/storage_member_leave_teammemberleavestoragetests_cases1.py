"""按场景拆分的回归用例；由原测试类组合并收集。"""
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from core.storage.teams import repository as store
from tests.support_pg import PostgresTestCase
from tests.storage_support import team_registration_records
from tests.storage_support import storage_member_leave_dbfacts1


class TeamMemberLeaveStorageTestsCases1:
    def test_confirmed_leave_releases_member_invitation_and_local_ownership(self):
        invitation = self.invitation()
        result = self.apply()
        self.assertEqual("left", result["member"]["membership_state"])
        self.assertTrue(result["local_binding_released"])
        self.assertIsNone(result["reason_code"])
        self.assertIsNone(self.owner())
        saved = store.get_invitation(self.team["id"], invitation["id"])
        self.assertEqual("left", saved["membership_state"])
        self.assertEqual("accepted", saved["invitation_state"])
        self.assertFalse(saved["active"])
        self.assertFalse(saved["seat_reserved"])
        other = self.bind(2, "workspace-next")
        self.assertEqual([], store.get_account_states(
            other["id"], [self.accounts[1]])[self.accounts[1]]["other_teams"])
        self.assertEqual(0, store.get_team(self.team["id"])["confirmed_member_count"])


    def test_pending_invitation_remains_a_real_separate_occupation_after_leave(self):
        invitation = self.invitation(state="pending", execution="none")
        result = self.apply()
        self.assertEqual("left", result["member"]["membership_state"])
        self.assertFalse(result["local_binding_released"])
        self.assertEqual("team_member_leave_invitation_active", result["reason_code"])
        saved = store.get_invitation(self.team["id"], invitation["id"])
        self.assertEqual("pending", saved["invitation_state"])
        self.assertTrue(saved["active"])
        self.assertTrue(saved["seat_reserved"])
        self.assertIsNotNone(self.owner())


    def test_active_join_is_preserved_while_old_membership_becomes_left(self):
        invitation = self.invitation(execution="running")
        result = self.apply()
        self.assertEqual("left", result["member"]["membership_state"])
        self.assertFalse(result["local_binding_released"])
        self.assertEqual("running", store.get_invitation(
            self.team["id"], invitation["id"])["execution_status"])
        self.assertIsNotNone(self.owner())


    def test_late_leave_does_not_erase_a_newer_confirmed_rejoin(self):
        later = self.checked + timedelta(seconds=5)
        storage_member_leave_dbfacts1.facts_late_leave_does_not_erase_a_newer_confirmed_rejoin_3(self.member, later)
        result = self.apply()
        self.assertEqual("joined", result["member"]["membership_state"])
        self.assertTrue(result["superseded"])
        self.assertFalse(result["local_binding_released"])
        self.assertEqual("team_member_leave_newer_evidence", result["reason_code"])
        self.assertIsNotNone(self.owner())


    def test_identity_mismatch_never_releases_another_members_binding(self):
        for changes in ({"remote_user_id": "replacement-user"}, {"account_id": self.accounts[2]}):
            with self.subTest(changes=changes), self.assertRaises(store.TeamError) as caught:
                self.apply(**changes)
            self.assertEqual("team_member_leave_target_changed", caught.exception.code)
        self.assertEqual("joined", store.get_member(
            self.team["id"], self.member["id"])["membership_state"])
        self.assertIsNotNone(self.owner())


    def test_management_version_change_does_not_invalidate_members_own_leave(self):
        storage_member_leave_dbfacts1.facts_management_version_change_does_not_invalidate_members_own_leave_4(self.team)
        self.assertTrue(self.apply()["local_binding_released"])


    def test_target_becoming_manager_retains_manager_binding_after_remote_leave(self):
        storage_member_leave_dbfacts1.facts_target_becoming_manager_retains_manager_binding_after_remote_leave_5(self.accounts, self.team)
        result = self.apply()
        self.assertEqual("left", result["member"]["membership_state"])
        self.assertFalse(result["local_binding_released"])
        self.assertEqual("team_member_leave_manager_changed", result["reason_code"])
        self.assertIsNotNone(self.owner())


    def test_repeat_receipt_keeps_departure_idempotent_and_releases_email_only_history(self):
        invitation = self.invitation(linked=False)
        first = self.apply()
        second = self.apply()
        self.assertTrue(first["local_binding_released"])
        self.assertTrue(second["local_binding_released"])
        self.assertEqual(self.checked, second["member"]["last_verified_at"])
        self.assertFalse(store.get_invitation(self.team["id"], invitation["id"])["seat_reserved"])


    def test_original_remote_receipt_survives_a_subsequent_local_identity_conflict(self):
        storage_member_leave_dbfacts1.facts_original_remote_receipt_survives_a_subsequent_local_identity_conflict_6(self.accounts, self.checked, self.member, self.team)
        with self.assertRaises(store.TeamError):
            self.apply(remote_user_id="different-user")
        receipt = storage_member_leave_dbfacts1.facts_original_remote_receipt_survives_a_subsequent_local_identity_conflict_7()
        self.assertEqual(self.accounts[1], receipt["facts"]["actor_account_id"])


    def test_recovery_finds_only_verified_receipt_for_the_exact_actor_and_member(self):
        for ordinal, facts in enumerate((
            {"actor_account_id": self.accounts[1], "remote_user_id": "leaving-user", "verified": True},
            {"actor_account_id": self.accounts[2], "remote_user_id": "leaving-user", "verified": True},
            {"actor_account_id": self.accounts[1], "remote_user_id": "replacement-user", "verified": True},
            {"actor_account_id": self.accounts[1], "remote_user_id": "leaving-user", "verified": False},
        )):
            store.save_execution_receipt(
                self.team["id"], request_key=f"receipt-{ordinal}", workspace_id=self.team["workspace_id"],
                manager_account_id=self.team["manager_account_id"],
                manager_revision=self.team["manager_revision"], execution_fence=ordinal,
                kind="member_leave", facts={
                    **facts, "member_id": self.member["id"], "checked_at": self.checked,
                },
            )
        receipt = store.find_member_leave_receipt(
            self.team["id"], self.member["id"], account_id=self.accounts[1],
            remote_user_id="leaving-user", workspace_id=self.team["workspace_id"],
        )
        self.assertEqual("receipt-0", receipt["request_key"])


    def test_late_join_receipt_cannot_revive_an_explicit_departure(self):
        self.apply()
        invitation = self.invitation(at=self.at)
        store.save_execution_receipt(
            self.team["id"], invitation_id=invitation["id"], request_key="old-join",
            workspace_id=self.team["workspace_id"],
            manager_account_id=self.team["manager_account_id"],
            manager_revision=self.team["manager_revision"], execution_fence=invitation["execution_fence"],
            kind="member_verify", facts={
                "observed_at": self.at, "last_verified_at": self.checked + timedelta(seconds=5),
                "membership_state": "joined", "remote_user_id": "leaving-user",
            },
        )
        self.assertEqual("left", store.get_member(
            self.team["id"], self.member["id"])["membership_state"])
        self.assertIsNone(self.owner())


    def test_new_join_after_departure_is_applied_normally(self):
        invitation = self.invitation()
        self.apply()
        started = store.start_invitation_execution(
            self.team["id"], invitation["id"], task_id=222, run_id=333,
        )
        later = self.checked + timedelta(seconds=5)
        store.save_execution_receipt(
            self.team["id"], invitation_id=invitation["id"], request_key="new-join",
            workspace_id=self.team["workspace_id"],
            manager_account_id=self.team["manager_account_id"],
            manager_revision=self.team["manager_revision"], execution_fence=started["execution_fence"],
            kind="member_verify", facts={
                "observed_at": later, "last_verified_at": later,
                "membership_state": "joined", "remote_user_id": "leaving-user",
            },
        )
        self.assertEqual("joined", store.get_member(
            self.team["id"], self.member["id"])["membership_state"])
        self.assertIsNotNone(self.owner())


    def test_snapshot_started_before_leave_cannot_restore_old_membership(self):
        self.apply()
        store.apply_sync_snapshot(
            self.team["id"], workspace_id=self.team["workspace_id"],
            manager_account_id=self.team["manager_account_id"],
            manager_revision=self.team["manager_revision"],
            members=[{"remote_user_id": "leaving-user", "account_id": self.accounts[1],
                      "email": "leave-1@example.test", "role": "member"}],
            members_complete=True, invitations_complete=True,
            observed_at=self.at + timedelta(seconds=1),
        )
        self.assertEqual("left", store.get_member(
            self.team["id"], self.member["id"])["membership_state"])
        self.assertIsNone(self.owner())


    def test_departure_only_releases_ownership_belonging_to_the_target_team(self):
        other = self.bind(2, "workspace-other")
        storage_member_leave_dbfacts1.facts_departure_only_releases_ownership_belonging_to_the_target_team_8(self.accounts, other)
        self.assertTrue(self.apply()["local_binding_released"])
        self.assertEqual(other["id"], self.owner()["team_id"])


    def test_unadmitted_old_join_request_is_reported_without_inventing_an_invitation(self):
        request = store.create_join_request(
            self.team["id"], targets=[{
                "account_id": self.accounts[1], "email_snapshot": "leave-1@example.test",
            }],
        )
        result = self.apply()
        self.assertEqual("left", result["member"]["membership_state"])
        self.assertTrue(result["local_binding_released"])
        self.assertEqual("team_member_leave_join_pending", result["reason_code"])
        self.assertIsNone(self.owner())
        self.assertEqual(0, store.list_invitations(self.team["id"], {})["total"])
        self.assertEqual("pending", store.list_join_items(
            self.team["id"], request["id"])["items"][0]["acceptance_status"])


    def test_old_join_parent_terminally_settles_remaining_leave_occupation(self):
        invitation = self.invitation(execution="running")
        self.save_leave_receipt()
        self.assertFalse(self.apply()["local_binding_released"])
        self.assertIsNotNone(self.owner())
        settled = store.update_invitation(
            self.team["id"], invitation["id"], execution_fence=invitation["execution_fence"],
            changes={"execution_status": "failed", "active": False, "reason_code": "team_save_failed"},
        )
        self.assertEqual("failed", settled["execution_status"])
        self.assertEqual("team_save_failed", settled["reason_code"])
        self.assertEqual("left", settled["membership_state"])
        self.assertFalse(settled["seat_reserved"])
        self.assertIsNone(self.owner())


    def test_terminal_join_preserves_pending_remote_invitation_after_departure(self):
        invitation = self.invitation(state="pending", execution="running")
        self.save_leave_receipt()
        self.apply()
        settled = store.update_invitation(
            self.team["id"], invitation["id"],
            changes={"execution_status": "failed", "active": False},
        )
        self.assertEqual("pending", settled["invitation_state"])
        self.assertTrue(settled["seat_reserved"])
        self.assertIsNotNone(self.owner())


    def test_terminal_old_join_does_not_release_a_newly_confirmed_membership(self):
        invitation = self.invitation(execution="running")
        self.save_leave_receipt()
        self.apply()
        later = self.checked + timedelta(seconds=5)
        store.save_execution_receipt(
            self.team["id"], invitation_id=invitation["id"], request_key="later-confirmed-join",
            workspace_id=self.team["workspace_id"],
            manager_account_id=self.team["manager_account_id"],
            manager_revision=self.team["manager_revision"], execution_fence=invitation["execution_fence"],
            kind="member_verify", facts={
                "observed_at": later, "last_verified_at": later,
                "membership_state": "joined", "remote_user_id": "leaving-user",
            },
        )
        settled = store.update_invitation(
            self.team["id"], invitation["id"],
            changes={"execution_status": "failed", "active": False},
        )
        self.assertEqual("joined", settled["membership_state"])
        self.assertTrue(settled["seat_reserved"])
        self.assertIsNotNone(self.owner())
