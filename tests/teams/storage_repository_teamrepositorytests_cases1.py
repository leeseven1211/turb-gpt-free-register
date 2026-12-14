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


class TeamRepositoryTestsCases1:
    def test_external_invitation_normalizes_and_reuses_without_creating_managed_account(self):
        team = self.bind()
        self.joined_snapshot(team)
        first = self.store.prepare_external_invitation(team["id"], " Friend@Example.test ")
        second = self.store.prepare_external_invitation(team["id"], "friend@example.test")
        self.assertEqual(first["id"], second["id"])
        self.assertEqual("email:friend@example.test", first["target_key"])
        self.assertEqual("friend@example.test", first["email_snapshot"])
        self.assertIsNone(first["account_id"])
        self.assertTrue(first["invite_only"])
        self.assertEqual(1, self.store.get_capacity(team["id"])["occupied_count"])
        observed_1_1 = storage_repository_dbfacts1.facts_external_invitation_normalizes_and_reuses_without_creating_managed_account_1()
        self.assertEqual(8, observed_1_1)
        with self.assertRaises(self.store.TeamError) as caught:
            self.store.prepare_external_invitation(team["id"], " PERSON-2@EXAMPLE.TEST ")
        self.assertEqual("account_managed", caught.exception.code)
        self.assertEqual(409, caught.exception.status)


    def test_external_retry_keeps_invite_only_after_email_becomes_managed(self):
        team = self.bind()
        invitation = self.store.prepare_external_invitation(team["id"], "friend@example.test")
        request = self.store.create_join_request(team["id"], targets=[{
            "account_id": None, "email_snapshot": invitation["email_snapshot"],
            "input_invitation_id": invitation["id"],
        }])
        linked = team_registration_records.seed_accounts( [{"email": "friend@example.test"}])[0]
        first = self.store.accept_join_item(team["id"], request["id"], 0)
        self.assertEqual("accepted", first["acceptance_status"])
        self.assertIsNone(first["account_id"])
        self.assertEqual(linked, self.store.get_invitation(team["id"], invitation["id"])["account_id"])
        self.store.update_invitation(team["id"], invitation["id"], changes={
            "execution_status": "failed", "active": False,
        })
        copied = self.store.create_retry_join_request(team["id"], request["id"])
        retried = self.store.accept_join_item(team["id"], copied["id"], 0)
        self.assertEqual("accepted", retried["acceptance_status"])
        self.assertIsNone(retried["account_id"])
        jobs = self.store.claim_outbox(kinds=["team_join_target"])
        self.assertTrue(jobs)
        self.assertTrue(all(job["payload"]["invite_only"] is True for job in jobs))
        observed_2_1 = storage_repository_dbfacts1.facts_external_retry_keeps_invite_only_after_email_becomes_managed_2(linked)
        self.assertEqual(0, observed_2_1)


    def test_concurrent_external_requests_reuse_one_target_and_exact_execution(self):
        team = self.bind()
        invitation = self.store.prepare_external_invitation(team["id"], "friend@example.test")
        requests = [self.store.create_join_request(team["id"], targets=[{
            "account_id": None, "email_snapshot": invitation["email_snapshot"],
            "input_invitation_id": invitation["id"],
        }]) for _ in range(2)]
        barrier, worker_state = Barrier(2), local()
        require_team = self.store._require_team

        def synchronized_team_lock(db, team_id, *, lock=False):
            if lock and not getattr(worker_state, "reached_team_lock", False):
                worker_state.reached_team_lock = True
                barrier.wait(timeout=10)
            return require_team(db, team_id, lock=lock)

        def enqueue(db, kind, payload):
            return {"task_id": 1001, "run_id": 2001}

        with patch.object(self.store, "_require_team", side_effect=synchronized_team_lock):
            with ThreadPoolExecutor(max_workers=2) as pool:
                accepted = list(pool.map(
                    lambda request: self.store.accept_join_item(
                        team["id"], request["id"], 0, task_factory=enqueue), requests))
        self.assertEqual(["accepted", "reused"], sorted(row["acceptance_status"] for row in accepted))
        self.assertEqual({1001}, {row["task_id"] for row in accepted})
        self.assertEqual({2001}, {row["run_id"] for row in accepted})
        observed_3_1 = storage_repository_dbfacts1.facts_concurrent_external_requests_reuse_one_target_and_exact_execution_3()
        self.assertEqual(1, observed_3_1)


    def test_positive_member_snapshot_confirms_external_join_without_auth_context(self):
        team = self.bind()
        invitation = self.store.prepare_external_invitation(team["id"], "friend@example.test")
        self.store.update_invitation(team["id"], invitation["id"], changes={"invitation_state": "pending"})
        joined_at = datetime.now(timezone.utc)
        arguments = dict(
            workspace_id=team["workspace_id"], manager_account_id=team["manager_account_id"],
            manager_revision=team["manager_revision"], invitations=[],
            members=[{"remote_user_id": "external-friend", "email": " FRIEND@example.test ",
                      "membership_state": "joined", "role": "member"}],
        )
        self.store.apply_sync_snapshot(team["id"], **{**arguments, "members": []}, observed_at=joined_at,
                                       members_complete=False, invitations_complete=False)
        pending = self.store.get_invitation(team["id"], invitation["id"])
        self.assertEqual("unconfirmed", pending["membership_state"])
        self.assertFalse(pending["local_saved"])
        self.store.apply_sync_snapshot(team["id"], **arguments, observed_at=joined_at + timedelta(seconds=1),
                                       members_complete=False, invitations_complete=False)
        confirmed = self.store.get_invitation(team["id"], invitation["id"])
        self.assertEqual("accepted", confirmed["invitation_state"])
        self.assertEqual("joined", confirmed["membership_state"])
        self.assertTrue(confirmed["local_saved"])
        self.store.apply_sync_snapshot(
            team["id"], **{**arguments, "members": []}, observed_at=joined_at - timedelta(seconds=1),
            members_complete=True, invitations_complete=True,
        )
        self.assertEqual("joined", self.store.get_invitation(team["id"], invitation["id"])["membership_state"])
        observed_4_1 = storage_repository_dbfacts1.facts_positive_member_snapshot_confirms_external_join_without_auth_context_4()
        self.assertEqual(0, observed_4_1)


    def test_managed_member_snapshot_confirms_membership_and_keeps_failed_join_receipt(self):
        team = self.bind()
        request = self.request(team)
        target = self.store.accept_join_item(team["id"], request["id"], 0)
        invitation_id = target["invitation_id"]
        self.store.update_invitation(team["id"], invitation_id, changes={
            "invitation_state": "pending", "remote_invitation_id": "sent-invite",
            "execution_status": "failed", "reason_code": "team_accept_failed",
            "error_message": "接受邀请失败", "active": False,
        })
        other = self.accept(team, index=3)
        original = self.store.list_join_items(team["id"], request["id"])["items"][0]
        self.assertEqual(("failed", "team_accept_failed"), (original["execution_status"], original["reason_code"]))
        self.sync_members(team, [{"email": " PERSON-2@EXAMPLE.TEST "}])
        saved = self.store.get_invitation(team["id"], invitation_id)
        self.assertEqual("joined", saved["membership_state"])
        self.assertFalse(saved["local_saved"])
        self.assertEqual(("pending", "sent-invite", "failed", "team_accept_failed", "接受邀请失败"),
                         tuple(saved[key] for key in ("invitation_state", "remote_invitation_id",
                                                      "execution_status", "reason_code", "error_message")))
        self.assertEqual(original, self.store.list_join_items(team["id"], request["id"])["items"][0])
        unmatched = self.store.get_invitation(team["id"], other["invitation_id"])
        self.assertEqual("unconfirmed", unmatched["membership_state"])


    def test_only_transition_into_joined_membership_clears_account_archive(self):
        from core.storage.accounts.bulk_mutations import archive_many

        team = self.bind()
        another_team = self.bind(index=1, workspace="workspace-b")
        account_id = self.accounts[2]
        member = {"email": " PERSON-2@example.test ", "remote_user_id": "member-two"}
        archive_many([account_id])
        self.sync_members(team, [{**member, "membership_state": "unconfirmed"}])
        account = team_registration_records.snapshot_account( account_id)
        self.assertTrue(account["archived"])
        self.assertIsNotNone(account["archived_at"])

        self.sync_members(team, [member])
        account = team_registration_records.snapshot_account( account_id)
        self.assertFalse(account["archived"])
        self.assertIsNone(account["archived_at"])

        archive_many([account_id])
        archived_at = team_registration_records.snapshot_account( account_id)["archived_at"]
        self.sync_members(team, [member])
        self.sync_members(another_team, [member])
        account = team_registration_records.snapshot_account( account_id)
        self.assertTrue(account["archived"])
        self.assertEqual(archived_at, account["archived_at"])

        self.sync_members(team, [{**member, "membership_state": "left"}])
        self.sync_members(another_team, [{**member, "membership_state": "left"}])
        self.assertTrue(team_registration_records.snapshot_account( account_id)["archived"])
        self.sync_members(team, [member])
        self.assertFalse(team_registration_records.snapshot_account( account_id)["archived"])


    def test_managed_invitation_ignores_another_workspace_and_older_member_evidence(self):
        team = self.bind()
        other_team = self.bind(index=1, workspace="workspace-b")
        invitation_id = self.accept(team)["invitation_id"]
        verified_at = datetime.now(timezone.utc)
        self.store.update_invitation(team["id"], invitation_id, changes={"last_verified_at": verified_at})
        for workspace, observed_at in ((other_team, verified_at), (team, verified_at - timedelta(seconds=1))):
            self.sync_members(workspace, [{"email": "person-2@example.test"}], at=observed_at)
            saved = self.store.get_invitation(team["id"], invitation_id)
            self.assertEqual("unconfirmed", saved["membership_state"])
            self.assertEqual(verified_at, saved["last_verified_at"])


    def test_managed_invitation_needs_current_unambiguous_member_identity(self):
        team = self.bind()
        ids = {index: self.accept(team, index)["invitation_id"] for index in (2, 3, 4)}
        team_registration_records.seed_accounts( [{"email": "PERSON-4@example.test"}])
        self.sync_members(team, [
            {"account_id": self.accounts[2], "email": "person-3@example.test"},
            {"account_id": self.accounts[3], "remote_user_id": "no-email"},
            {"account_id": self.accounts[4], "email": "person-4@example.test"},
        ])
        for invitation_id in ids.values():
            self.assertEqual("unconfirmed", self.store.get_invitation(team["id"], invitation_id)["membership_state"])


    def test_managed_invitation_does_not_project_member_rejected_as_stale(self):
        team = self.bind()
        invitation_id = self.accept(team)["invitation_id"]
        at = datetime.now(timezone.utc)
        # 逐账号核验的时间可以晚于团队名单，历史邀请也可能尚未投影该成员事实。
        storage_repository_dbfacts1.facts_managed_invitation_does_not_project_member_rejected_as_stale_5(at, self.accounts, team)
        self.sync_members(team, [{"remote_user_id": "known", "email": "person-2@example.test"}], at=at)
        self.assertEqual("unconfirmed", self.store.get_invitation(team["id"], invitation_id)["membership_state"])


    def test_managed_invitation_leaves_after_two_complete_member_absences(self):
        team = self.bind()
        invitation_id = self.accept(team)["invitation_id"]
        self.store.update_invitation(team["id"], invitation_id, changes={
            "invitation_state": "pending", "remote_invitation_id": "original", "local_saved": True,
        })
        member = {"remote_user_id": "member-two", "email": "person-2@example.test"}
        alternate = {"remote_user_id": "another-member-id", "email": "person-2@example.test"}
        for members, complete, expected in (
            ([member], False, "joined"), ([], False, "joined"), ([], True, "joined"),
            ([member], False, "joined"), ([alternate], True, "joined"), ([alternate], True, "joined"),
            ([], True, "joined"), ([], True, "left"),
        ):
            self.sync_members(team, members, complete=complete)
            invitation = self.store.get_invitation(team["id"], invitation_id)
            self.assertEqual(expected, invitation["membership_state"])
            self.assertTrue(invitation["local_saved"])
            self.assertEqual(("pending", "original"), (invitation["invitation_state"], invitation["remote_invitation_id"]))
