"""按场景拆分的回归用例；由原测试类组合并收集。"""
from __future__ import annotations
import importlib
import importlib.util
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier, local
from types import SimpleNamespace
from unittest.mock import patch
from tests.support_pg import PostgresTestCase
from tests.storage_support import team_registration_records
from tests.storage_support import storage_repository_dbfacts1


class TeamRepositoryTestsCases3:
    def test_outbox_stale_token_cannot_ack_reclaimed_work(self):
        team = self.bind()
        job = self.store.claim_outbox(lease_seconds=60)[0]
        storage_repository_dbfacts1.facts_outbox_stale_token_cannot_ack_reclaimed_work_9(job)
        newer = self.store.claim_outbox()[0]
        self.assertNotEqual(job["lease_token"], newer["lease_token"])
        self.assertFalse(self.store.complete_outbox(job["id"], job["lease_token"]))
        self.assertTrue(self.store.complete_outbox(newer["id"], newer["lease_token"]))


    def test_two_complete_absences_release_terminal_target_without_inventing_revocation(self):
        team = self.bind()
        self.joined_snapshot(team)
        item = self.accept(team)
        self.assertTrue(self.store.reserve_capacity(team["id"], item["invitation_id"])["reserved"])
        self.store.update_invitation(team["id"], item["invitation_id"], changes={
            "invitation_state": "pending", "execution_status": "failed", "active": False,
        })
        self.joined_snapshot(team)
        first = self.store.get_invitation(team["id"], item["invitation_id"])
        self.assertEqual(first["invitation_state"], "pending")
        self.assertTrue(first["seat_reserved"])
        self.joined_snapshot(team)
        second = self.store.get_invitation(team["id"], item["invitation_id"])
        self.assertEqual(second["invitation_state"], "unconfirmed")
        self.assertFalse(second["seat_reserved"])
        self.assertFalse(self.store.get_account_states(team["id"], [self.accounts[2]])[self.accounts[2]]["has_owner"])


    def test_two_complete_absences_do_not_release_active_or_manager_ownership(self):
        team = self.bind()
        self.joined_snapshot(team)
        item = self.accept(team)
        self.assertTrue(self.store.reserve_capacity(team["id"], item["invitation_id"])["reserved"])
        for _ in range(2):
            self.joined_snapshot(team)
        states = self.store.get_account_states(team["id"], [self.accounts[0], self.accounts[2]])
        self.assertTrue(states[self.accounts[0]]["has_owner"])
        self.assertTrue(states[self.accounts[2]]["has_owner"])
        self.assertTrue(self.store.get_invitation(team["id"], item["invitation_id"])["seat_reserved"])


    def test_membership_survives_first_absence_and_leaves_after_second_complete_absence(self):
        team = self.bind()
        self.joined_snapshot(team, extra_members=[{
            "remote_user_id": "member", "email": "person-2@example.test",
            "account_id": self.accounts[2], "membership_state": "joined",
        }])
        self.joined_snapshot(team)
        self.assertTrue(self.store.get_account_states(team["id"], [self.accounts[2]])[self.accounts[2]]["already_member"])
        self.joined_snapshot(team)
        self.assertFalse(self.store.get_account_states(team["id"], [self.accounts[2]])[self.accounts[2]]["already_member"])
        history = self.store.list_members(team["id"], {"membership_state": "left"})
        self.assertEqual(len(history["items"]), 1)


    def test_late_receipt_is_preserved_without_overwriting_newer_verified_invitation(self):
        team = self.bind()
        item = self.accept(team)
        execution = self.store.start_invitation_execution(team["id"], item["invitation_id"], task_id=10, run_id=11)
        requested_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        self.store.update_invitation(team["id"], item["invitation_id"], changes={
            "invitation_state": "revoked", "last_verified_at": datetime.now(timezone.utc),
        })
        receipt = self.store.save_execution_receipt(
            team["id"], invitation_id=item["invitation_id"], request_key="late-request",
            workspace_id=team["workspace_id"], manager_account_id=team["manager_account_id"],
            manager_revision=team["manager_revision"], execution_fence=execution["execution_fence"],
            kind="invite", facts={"invitation_state": "pending", "observed_at": requested_at.isoformat()},
        )
        self.assertEqual(receipt["facts"]["invitation_state"], "pending")
        self.assertEqual(self.store.get_invitation(team["id"], item["invitation_id"])["invitation_state"], "revoked")


    def test_remote_member_receipt_keeps_joined_when_auth_context_save_fails(self):
        from core.storage.accounts.bulk_mutations import archive_many

        team = self.bind()
        item = self.accept(team)
        execution = self.store.start_invitation_execution(team["id"], item["invitation_id"], task_id=10, run_id=11)
        archive_many([self.accounts[2]])
        self.store.save_execution_receipt(
            team["id"], invitation_id=item["invitation_id"], request_key="joined-request",
            workspace_id=team["workspace_id"], manager_account_id=team["manager_account_id"],
            manager_revision=team["manager_revision"], execution_fence=execution["execution_fence"],
            kind="member_verify", facts={"membership_state": "joined", "remote_user_id": "member-two"},
        )
        self.store.update_invitation(team["id"], item["invitation_id"], changes={
            "execution_status": "partial_success", "reason_code": "team_save_failed", "active": False,
        })
        invitation = self.store.get_invitation(team["id"], item["invitation_id"])
        self.assertEqual(invitation["membership_state"], "joined")
        self.assertFalse(invitation["local_saved"])
        member = self.store.list_members(team["id"])["items"][0]
        self.assertEqual(member["execution_status"], "partial_success")
        account = team_registration_records.snapshot_account( self.accounts[2])
        self.assertFalse(account["archived"])
        self.assertIsNone(account["archived_at"])


    def test_join_item_tracks_exact_run_without_rewriting_old_request_on_retry(self):
        team = self.bind()
        request = self.request(team)
        item = self.store.accept_join_item(team["id"], request["id"], 0)
        self.store.update_invitation(team["id"], item["invitation_id"], changes={
            "last_task_id": 50, "last_run_id": 51,
        })
        self.store.mark_join_item(team["id"], request["id"], 0, changes={"task_id": 50, "run_id": 51})
        self.store.update_invitation(team["id"], item["invitation_id"], changes={"execution_status": "failed"})
        old = self.store.list_join_items(team["id"], request["id"])["items"][0]
        self.assertEqual(old["execution_status"], "failed")
        self.store.start_invitation_execution(team["id"], item["invitation_id"], task_id=50, run_id=52)
        self.store.update_invitation(team["id"], item["invitation_id"], changes={"execution_status": "success"})
        old = self.store.list_join_items(team["id"], request["id"])["items"][0]
        self.assertEqual(old["run_id"], 51)
        self.assertEqual(old["execution_status"], "failed")


    def test_old_manager_ownership_requires_two_complete_absences_after_switch(self):
        team = self.bind()
        probe = self.store.create_probe(manager_account_id=self.accounts[1])
        probe = self.store.update_probe(probe["id"], status="success", workspaces=[{
            "workspace_id": team["workspace_id"], "workspace_type": "team",
            "can_manage": True, "role": "admin",
        }])
        team = self.store.patch_team(team["id"], expected_revision=team["revision"],
                                     changes={"manager_account_id": self.accounts[1]},
                                     probe_id=probe["id"], probe_revision=probe["revision"])
        for attempt in range(2):
            self.store.apply_sync_snapshot(
                team["id"], workspace_id=team["workspace_id"], manager_account_id=self.accounts[1],
                manager_revision=team["manager_revision"], members=[{
                    "remote_user_id": "new-manager", "account_id": self.accounts[1],
                    "email": "person-1@example.test", "role": "admin",
                }], invitations=[], members_complete=True, invitations_complete=True,
            )
            old_state = self.store.get_account_states(team["id"], [self.accounts[0]])[self.accounts[0]]
            self.assertEqual(old_state["has_owner"], attempt == 0)


    def test_concurrent_capacity_reservation_grants_only_one_net_new_seat(self):
        team = self.bind()
        self.joined_snapshot(team, seats=2)
        items = [self.accept(team, index) for index in (2, 3)]
        with ThreadPoolExecutor(max_workers=2) as pool:
            reservations = list(pool.map(
                lambda item: self.store.reserve_capacity(team["id"], item["invitation_id"]), items))
        self.assertEqual(sum(result["reserved"] for result in reservations), 1)
        self.assertEqual(self.store.get_capacity(team["id"])["occupied_count"], 2)


    def test_changed_supplied_invitation_identity_is_skipped_without_rebinding_target(self):
        team = self.bind()
        accepted = self.accept(team, 2)
        self.store.update_invitation(team["id"], accepted["invitation_id"], changes={
            "execution_status": "failed", "active": False,
        })
        request = self.store.create_join_request(team["id"], operation="retry", targets=[{
            "account_id": self.accounts[3], "email_snapshot": "person-3@example.test",
            "input_invitation_id": accepted["invitation_id"],
        }])
        result = self.store.accept_join_item(team["id"], request["id"], 0)
        self.assertEqual(result["acceptance_status"], "skipped")
        self.assertEqual(result["reason_code"], "account_identity_changed")
        self.assertEqual(result["account_id"], self.accounts[3])


    def test_remote_invitation_matches_unique_local_email_and_blocks_other_team(self):
        first, second = self.bind(), self.bind(1, "workspace-b")
        self.joined_snapshot(first, invitations=[{
            "remote_invitation_id": "external-invite", "email": "PERSON-2@example.test",
            "invitation_state": "pending",
        }])
        item = self.accept(second, 2)
        self.assertEqual(item["acceptance_status"], "skipped")
        self.assertEqual(item["reason_code"], "already_in_another_team")


    def test_member_receipt_updates_known_narrow_counts_without_faking_a_full_sync(self):
        team = self.bind()
        snapshot = self.joined_snapshot(team)
        item = self.accept(team)
        execution = self.store.start_invitation_execution(team["id"], item["invitation_id"], task_id=10, run_id=11)
        self.store.save_execution_receipt(
            team["id"], invitation_id=item["invitation_id"], request_key="known-count",
            workspace_id=team["workspace_id"], manager_account_id=team["manager_account_id"],
            manager_revision=team["manager_revision"], execution_fence=execution["execution_fence"],
            kind="member_verify", facts={"membership_state": "joined", "remote_user_id": "member-two"},
        )
        current = self.store.get_team(team["id"])
        self.assertEqual(current["confirmed_member_count"], 2)
        self.assertEqual(current["last_synced_at"], snapshot["last_synced_at"])


    def test_same_team_external_invitation_is_linked_to_exact_local_account_on_acceptance(self):
        team = self.bind()
        storage_repository_dbfacts1.facts_same_team_external_invitation_is_linked_to_exact_local_account_on_acceptance_10(team)
        item = self.accept(team, 2)
        invitation = self.store.get_invitation(team["id"], item["invitation_id"])
        self.assertEqual(invitation["account_id"], self.accounts[2])


    def test_old_manager_receipt_after_switch_is_applied_when_snapshot_precedes_action(self):
        original = self.bind()
        self.joined_snapshot(original)
        item = self.accept(original)
        execution = self.store.start_invitation_execution(original["id"], item["invitation_id"], task_id=10, run_id=11)
        requested_at = datetime.now(timezone.utc)
        probe = self.store.create_probe(manager_account_id=self.accounts[1])
        probe = self.store.update_probe(probe["id"], status="success", workspaces=[{
            "workspace_id": original["workspace_id"], "workspace_type": "team",
            "can_manage": True, "role": "admin",
        }])
        self.store.patch_team(original["id"], expected_revision=original["revision"],
                              changes={"manager_account_id": self.accounts[1]},
                              probe_id=probe["id"], probe_revision=probe["revision"])
        self.store.save_execution_receipt(
            original["id"], invitation_id=item["invitation_id"], request_key="old-manager-action",
            workspace_id=original["workspace_id"], manager_account_id=original["manager_account_id"],
            manager_revision=original["manager_revision"], execution_fence=execution["execution_fence"],
            kind="invite", facts={"invitation_state": "pending", "observed_at": requested_at.isoformat()},
        )
        self.assertEqual(self.store.get_invitation(original["id"], item["invitation_id"])["invitation_state"], "pending")
        self.assertEqual(self.store.get_team(original["id"])["manager_account_id"], self.accounts[1])


    def test_partial_positive_invitation_evidence_resets_complete_absence_chain(self):
        team = self.bind()
        self.joined_snapshot(team, invitations=[{
            "remote_invitation_id": "repeat-presence", "email": "person-2@example.test",
        }])
        self.joined_snapshot(team)
        self.store.apply_sync_snapshot(
            team["id"], workspace_id=team["workspace_id"], manager_account_id=team["manager_account_id"],
            manager_revision=team["manager_revision"], members=[], invitations=[{
                "remote_invitation_id": "repeat-presence", "email": "person-2@example.test",
                "invitation_state": "pending",
            }], members_complete=False, invitations_complete=False,
        )
        self.joined_snapshot(team)
        invitation = self.store.list_invitations(team["id"])["items"][0]
        self.assertEqual(invitation["invitation_state"], "pending")
