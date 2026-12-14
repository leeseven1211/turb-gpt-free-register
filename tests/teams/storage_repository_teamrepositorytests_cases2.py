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


class TeamRepositoryTestsCases2:
    def test_late_member_verify_cannot_undo_confirmed_departure_but_newer_verification_can_rejoin(self):
        team = self.bind()
        invitation_id = self.accept(team)["invitation_id"]
        execution = self.store.start_invitation_execution(team["id"], invitation_id, task_id=10, run_id=11)
        base = datetime.now(timezone.utc)

        def receipt(key, kind, offset, facts):
            return self.store.save_execution_receipt(
                team["id"], invitation_id=invitation_id, request_key=key, kind=kind,
                workspace_id=team["workspace_id"], manager_account_id=team["manager_account_id"],
                manager_revision=team["manager_revision"], execution_fence=execution["execution_fence"],
                facts={"observed_at": (base + timedelta(seconds=offset)).isoformat(), **facts},
            )

        def states():
            invitation = self.store.get_invitation(team["id"], invitation_id)
            members = self.store.list_members(team["id"], {"membership_state": None})["items"]
            return (invitation["membership_state"], [member["membership_state"] for member in members])

        member = {"remote_user_id": "member-two", "email": "person-2@example.test"}
        self.sync_members(team, [member], at=base)
        self.sync_members(team, [], complete=True, at=base + timedelta(seconds=2))
        self.sync_members(team, [], complete=True, at=base + timedelta(seconds=3))
        self.assertEqual(("left", ["left"]), states())

        verified = {"remote_user_id": "member-two", "membership_state": "joined"}
        old = receipt("after-departure-old", "member_verify", 1, {
            **verified, "last_verified_at": (base + timedelta(seconds=4)).isoformat(),
        })
        observed_6_1 = storage_repository_dbfacts1.facts_late_member_verify_cannot_undo_confirmed_departure_but_newer_verification_can_rejoin_6(old)
        self.assertEqual('joined', observed_6_1)
        self.assertEqual(("left", ["left"]), states())

        receipt("independent-invite", "invite", 2, {"invitation_state": "pending", "remote_invitation_id": "pending-2"})
        invitation = self.store.get_invitation(team["id"], invitation_id)
        self.assertEqual(("pending", "pending-2"), (invitation["invitation_state"], invitation["remote_invitation_id"]))
        self.assertEqual(("left", ["left"]), states())

        receipt("after-departure-new", "member_verify", 5, {
            **verified, "last_verified_at": (base + timedelta(seconds=6)).isoformat(),
        })
        self.assertEqual(("joined", ["joined"]), states())


    def test_late_member_verify_cannot_revive_departure_with_unconfirmed_invitation(self):
        team = self.bind()
        invitation_id = self.accept(team)["invitation_id"]
        execution = self.store.start_invitation_execution(team["id"], invitation_id, task_id=10, run_id=11)
        base = datetime.now(timezone.utc)
        scope = {
            "invitation_id": invitation_id, "workspace_id": team["workspace_id"],
            "manager_account_id": team["manager_account_id"], "manager_revision": team["manager_revision"],
            "execution_fence": execution["execution_fence"],
        }
        self.store.save_execution_receipt(team["id"], **scope, kind="invite", request_key="prior-invite", facts={
            "observed_at": (base + timedelta(seconds=2)).isoformat(), "invitation_state": "pending",
        })
        self.sync_members(team, [{"remote_user_id": "member-two", "email": "person-2@example.test"}], at=base)
        self.assertEqual("unconfirmed", self.store.get_invitation(team["id"], invitation_id)["membership_state"])
        self.assertEqual("joined", self.store.list_members(team["id"])["items"][0]["membership_state"])

        for offset in (3, 4):
            self.sync_members(team, [], complete=True, at=base + timedelta(seconds=offset))
        members = self.store.list_members(team["id"], {"membership_state": None})["items"]
        self.assertEqual(["left"], [member["membership_state"] for member in members])
        self.store.save_execution_receipt(
            team["id"], **scope, kind="member_verify", request_key="older-verification", facts={
                "membership_state": "joined", "remote_user_id": "member-two",
                "observed_at": (base + timedelta(seconds=2.5)).isoformat(),
                "last_verified_at": (base + timedelta(seconds=5)).isoformat(),
            },
        )
        invitation = self.store.get_invitation(team["id"], invitation_id)
        members = self.store.list_members(team["id"], {"membership_state": None})["items"]
        self.assertEqual("unconfirmed", invitation["membership_state"])
        self.assertEqual(["left"], [member["membership_state"] for member in members])


    def test_unlinked_remote_invitation_is_marked_invite_only(self):
        team = self.bind()
        self.joined_snapshot(team, invitations=[{
            "remote_invitation_id": "outside-system", "email": "friend@example.test",
            "invitation_state": "pending",
        }])
        invitation = self.store.list_invitations(team["id"])["items"][0]
        self.assertTrue(invitation["invite_only"])
        self.assertIsNone(invitation["account_id"])


    def test_external_accepted_history_does_not_keep_departed_member_or_reserved_seat(self):
        team = self.bind()
        invitation = self.store.prepare_external_invitation(team["id"], "friend@example.test")
        history = [{"email": "friend@example.test", "remote_invitation_id": "friend-history",
                    "invitation_state": "accepted"}]
        self.joined_snapshot(team, extra_members=[{
            "email": "friend@example.test", "remote_user_id": "friend", "membership_state": "joined",
        }], invitations=history)
        self.store.update_invitation(team["id"], invitation["id"], changes={"seat_reserved": True})
        self.joined_snapshot(team, invitations=history)
        first = self.store.get_invitation(team["id"], invitation["id"])
        self.assertEqual("joined", first["membership_state"])
        self.joined_snapshot(team, invitations=history)
        departed = self.store.get_invitation(team["id"], invitation["id"])
        self.assertEqual("accepted", departed["invitation_state"])
        self.assertEqual("left", departed["membership_state"])
        self.assertFalse(departed["seat_reserved"])
        self.assertEqual(1, self.store.get_capacity(team["id"])["occupied_count"])


    def test_binding_and_first_sync_outbox_commit_together(self):
        team = self.bind()
        self.assertEqual(team["last_sync_status"], "queued")
        self.assertIsNone(team["confirmed_member_count"])
        self.assertIsNone(team["pending_invite_count"])
        jobs = self.store.claim_outbox(kinds=["team_sync"])
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["payload"]["team_id"], team["id"])


    def test_binding_rolls_back_when_task_creation_fails(self):
        probe = self.store.create_probe(manager_account_id=self.accounts[0])
        probe = self.store.update_probe(
            probe["id"], status="success",
            workspaces=[{"workspace_id": "atomic", "workspace_type": "team",
                         "can_manage": True, "role": "owner"}],
        )
        def failing_task(conn, kind, payload):
            raise RuntimeError("测试受理失败")
        with self.assertRaisesRegex(RuntimeError, "测试受理失败"):
            self.store.bind_team(
                manager_account_id=self.accounts[0], workspace_id="atomic",
                probe_id=probe["id"], probe_revision=probe["revision"], task_factory=failing_task,
            )
        self.assertEqual(self.store.list_teams()["total"], 0)
        self.assertEqual(self.store.claim_outbox(), [])


    def test_concurrent_cross_team_acceptance_claims_account_once(self):
        first, second = self.bind(), self.bind(1, "workspace-b")
        requests = [self.request(first), self.request(second)]
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(
                lambda pair: self.store.accept_join_item(pair[0]["id"], pair[1]["id"], 0),
                [(first, requests[0]), (second, requests[1])],
            ))
        self.assertEqual(sorted(row["acceptance_status"] for row in results), ["accepted", "skipped"])
        skipped = next(row for row in results if row["acceptance_status"] == "skipped")
        self.assertEqual(skipped["reason_code"], "already_in_another_team")
        accepted = next(row for row in results if row["acceptance_status"] == "accepted")
        observed_7_0 = storage_repository_dbfacts1.facts_concurrent_cross_team_acceptance_claims_account_once_7(self.accounts)
        self.assertEqual(observed_7_0, 1)
        self.assertIsNotNone(accepted["invitation_id"])


    def test_unknown_snapshot_accepts_ownership_without_reserving_seat(self):
        team = self.bind()
        item = self.accept(team)
        invitation = self.store.get_invitation(team["id"], item["invitation_id"])
        self.assertEqual(item["acceptance_status"], "accepted")
        self.assertFalse(invitation["seat_reserved"])
        result = self.store.reserve_capacity(team["id"], invitation["id"])
        self.assertFalse(result["reserved"])
        self.assertEqual(result["reason_code"], "waiting_sync")
        self.assertIsNone(result["capacity"]["occupied_count"])


    def test_seat_union_deduplicates_member_invitation_and_local_reservation(self):
        team = self.bind()
        self.joined_snapshot(team, seats=2)
        item = self.accept(team)
        result = self.store.reserve_capacity(team["id"], item["invitation_id"])
        self.assertTrue(result["reserved"])
        self.store.update_invitation(team["id"], item["invitation_id"], changes={"invitation_state": "pending"})
        self.store.apply_sync_snapshot(
            team["id"], workspace_id=team["workspace_id"],
            manager_account_id=team["manager_account_id"], manager_revision=team["manager_revision"],
            members=[{"remote_user_id": "owner", "email": "person-0@example.test", "account_id": self.accounts[0]},
                     {"remote_user_id": "member", "email": "PERSON-2@example.test", "account_id": self.accounts[2]}],
            invitations=[{"remote_invitation_id": "inv-2", "email": "person-2@example.test",
                          "account_id": self.accounts[2], "invitation_state": "pending"}],
            members_complete=True, invitations_complete=True,
        )
        self.assertEqual(self.store.get_capacity(team["id"])["occupied_count"], 2)
        self.assertTrue(self.store.reserve_capacity(team["id"], item["invitation_id"])["reserved"])
        self.assertFalse(self.store.reserve_capacity(team["id"], self.accept(team, 3)["invitation_id"])["reserved"])


    def test_zero_purchased_seats_does_not_fall_back_to_local_limit(self):
        team = self.bind(limit=10)
        self.joined_snapshot(team, seats=0)
        capacity = self.store.get_capacity(team["id"])
        self.assertEqual(capacity["effective_limit"], 0)
        self.assertEqual(capacity["basis"], "purchased_seats")


    def test_incomplete_or_missing_member_snapshot_preserves_joined_history(self):
        team = self.bind()
        self.joined_snapshot(team, extra_members=[{
            "remote_user_id": "member", "email": "person-2@example.test",
            "account_id": self.accounts[2], "membership_state": "joined",
        }])
        self.store.apply_sync_snapshot(
            team["id"], workspace_id=team["workspace_id"],
            manager_account_id=team["manager_account_id"], manager_revision=team["manager_revision"],
            members=[], invitations=[], members_complete=False, invitations_complete=False,
        )
        states = self.store.get_account_states(team["id"], [self.accounts[2]])
        self.assertTrue(states[self.accounts[2]]["already_member"])
        self.assertIsNone(self.store.get_capacity(team["id"])["occupied_count"])
        self.joined_snapshot(team)
        self.assertTrue(self.store.get_account_states(team["id"], [self.accounts[2]])[self.accounts[2]]["already_member"])


    def test_old_manager_receipt_is_saved_without_replacing_current_configuration(self):
        team = self.bind()
        item = self.accept(team)
        execution = self.store.start_invitation_execution(team["id"], item["invitation_id"], task_id=10, run_id=11)
        newer = self.store.patch_team(team["id"], expected_revision=team["revision"], changes={"display_name": "新备注"})
        receipt = self.store.save_execution_receipt(
            team["id"], invitation_id=item["invitation_id"], request_key="remote-request-1",
            workspace_id=team["workspace_id"], manager_account_id=team["manager_account_id"],
            manager_revision=team["manager_revision"], execution_fence=execution["execution_fence"],
            kind="invite", facts={"invitation_state": "pending", "remote_invitation_id": "remote-one"},
        )
        self.assertEqual(receipt["manager_revision"], team["manager_revision"])
        self.assertEqual(self.store.get_team(team["id"])["display_name"], newer["display_name"])
        self.assertEqual(self.store.get_invitation(team["id"], item["invitation_id"])["invitation_state"], "pending")


    def test_global_request_receipt_conflicts_across_paths_and_replays_old_response(self):
        observed_8_0 = storage_repository_dbfacts1.facts_global_request_receipt_conflicts_across_paths_and_replays_old_response_8()
        self.assertIsNone(observed_8_0)
        self.assertEqual(self.store.request_receipt("same-key", path="/one", fingerprint="first")["response_json"],
                         {"saved": True})
        with self.assertRaisesRegex(Exception, "幂等"):
            self.store.request_receipt("same-key", path="/two", fingerprint="first")


    def test_workspace_auth_contexts_do_not_overwrite_another_member(self):
        team = self.bind()
        for index in (2, 3):
            self.store.put_auth_context(team["id"], self.accounts[index], workspace_id=team["workspace_id"],
                                        identity_ref=f"user-{index}", encrypted_context=f"encrypted-{index}")
        self.assertEqual(self.store.get_auth_context(team["id"], self.accounts[2])["encrypted_context"], "encrypted-2")
        self.assertEqual(self.store.get_auth_context(team["id"], self.accounts[3])["encrypted_context"], "encrypted-3")
