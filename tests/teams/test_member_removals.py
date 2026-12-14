"""母号移出成员的身份、回执闭环和重跑回归。"""
from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import patch

from core.operations import task_gateway
from core.storage import postgres, records
from core.storage.operations import store as operations
from core.teams import member_remove, service
from core.teams.errors import TeamError
from tests.support_pg import PostgresTestCase
from tests.teams import test_execution as fixture


class TeamMemberRemovalTests(PostgresTestCase):
    setUp = fixture.TeamExecutionTests.setUp
    tearDown = fixture.TeamExecutionTests.tearDown
    bind = fixture.TeamExecutionTests.bind
    run_task = fixture.TeamExecutionTests.run_task
    ready = fixture.TeamExecutionTests.ready
    child = fixture.TeamExecutionTests.child
    interrupt = fixture.TeamExecutionTests.interrupt

    def team_members(self):
        team = self.bind()
        members = [{"remote_user_id": f"user-{index}", "account_id": account,
                    "email": f"execution-{index}@example.test", "role": "owner" if index == 0 else "member"}
                   for index, account in enumerate(self.accounts[:3])]
        members.append({"remote_user_id": "external", "email": "external@example.test", "role": "member"})
        self.store.apply_sync_snapshot(team["id"], workspace_id=team["workspace_id"],
            manager_account_id=self.accounts[0], manager_revision=team["manager_revision"], members=members,
            invitations=[], members_complete=True, invitations_complete=True)
        return self.store.get_team(team["id"]), {
            item["remote_user_id"]: item for item in self.store.list_members(team["id"])["items"]}

    def submit(self, team, members, *, key="member-remove-submit-request-0001"):
        with patch.object(task_gateway, "notify_dispatch"):
            return service.remove_members(str(team["id"]), {
                "member_ids": [str(item["id"]) for item in members]}, key)

    def drive(self, submitted, remote):
        with patch.object(member_remove, "remove_member", side_effect=remote):
            for _ in range(30):
                self.ready(int(submitted["run_id"]))
                result = self.run_task("team_member_remove", int(submitted["run_id"]))
                if result["status"] != "deferred":
                    return result
                parent = operations.get_run(int(submitted["run_id"]))
                child_id = parent["data"].get("remove_child_run_id")
                child = operations.get_run(int(child_id)) if child_id else None
                if child and child["status"] == "queued":
                    self.ready(child["id"])
                    self.run_task("team_member_remove", child["id"])
        self.fail("成员移出任务未在预期轮次收口")

    def retry(self, submitted):
        return self.execution.retry_task(operations.get_task(int(submitted["task_id"])),
                                         request_key="member-remove-retry-request-0001")

    def test_deactivated_target_uses_manager_identity_and_confirms_three_receipts(self):
        team, members = self.team_members()
        records.patch_row(records.ACCOUNTS, self.accounts[1], {"account_status": "deactivated"})
        submitted = self.submit(team, [members["user-1"]])
        self.assertEqual(submitted, self.submit(team, [members["user-1"]]))
        remote = _RemoveRemote()
        self.assertEqual("success", self.drive(submitted, remote)["status"])
        self.assertEqual([(self.accounts[0], "user-1")], remote.calls)
        child = self.child(submitted["task_id"], "team_member_remove")
        self.assertEqual(self.accounts[0], child["account_id"])
        run = operations.get_run(child["last_run_id"])
        self.assertEqual("confirmed", run["data"]["remote_receipt"]["receipt_state"])
        detail = run["data"]["remote_receipt"]["detail"]
        for key in ("remote_result_confirmed", "local_business_writeback_confirmed", "local_readback_confirmed"):
            self.assertTrue(detail[key])
        self.assertEqual("left", self.store.get_member(team["id"], members["user-1"]["id"])["membership_state"])
        self.assertEqual(3, self.store.get_team(team["id"])["confirmed_member_count"])

    def test_external_member_without_local_account_can_be_removed(self):
        team, members = self.team_members()
        submitted = self.submit(team, [members["external"]])
        remote = _RemoveRemote()
        self.assertEqual("success", self.drive(submitted, remote)["status"])
        saved = self.store.get_member(team["id"], members["external"]["id"])
        self.assertIsNone(saved["account_id"])
        self.assertEqual("left", saved["membership_state"])
        self.assertEqual(["external"], remote.deleted)

    def test_unknown_response_rerun_reads_absence_and_does_not_delete_twice(self):
        team, members = self.team_members()
        submitted = self.submit(team, [members["user-1"]])
        remote = _RemoveRemote()
        remote.unknown.add("user-1")
        self.assertEqual("failed", self.drive(submitted, remote)["status"])
        self.assertEqual("joined", self.store.get_member(team["id"], members["user-1"]["id"])["membership_state"])
        remote.unknown.clear()
        self.assertEqual("success", self.drive(self.retry(submitted), remote)["status"])
        self.assertEqual(["user-1"], remote.deleted)
        self.assertEqual(2, len(remote.calls))

    def test_saved_remote_receipt_repairs_local_failure_without_remote_repetition(self):
        team, members = self.team_members()
        submitted = self.submit(team, [members["user-1"]])
        remote = _RemoveRemote()
        with patch.object(self.store, "apply_member_remove_receipt", side_effect=TeamError("team_save_failed", "替身保存失败")):
            self.assertEqual("failed", self.drive(submitted, remote)["status"])
        self.assertEqual("success", self.drive(self.retry(submitted), remote)["status"])
        self.assertEqual([(self.accounts[0], "user-1")], remote.calls)
        self.assertEqual(["user-1"], remote.deleted)

    def test_local_receipt_repair_does_not_require_deactivated_manager(self):
        team, members = self.team_members()
        submitted = self.submit(team, [members["user-1"]])
        remote = _RemoveRemote()
        with patch.object(self.store, "apply_member_remove_receipt", side_effect=TeamError("team_save_failed", "替身保存失败")):
            self.assertEqual("failed", self.drive(submitted, remote)["status"])
        records.patch_row(records.ACCOUNTS, self.accounts[0], {"account_status": "deactivated"})
        retried = self.retry(submitted)
        self.assertEqual("success", self.drive(retried, remote)["status"])
        self.assertEqual(1, len(remote.calls))
        child = self.child(retried["task_id"], "team_member_remove")
        self.assertIsNone(child["account_id"])

    def test_current_manager_is_rejected_before_task_submission(self):
        team, members = self.team_members()
        with self.assertRaises(TeamError) as caught:
            self.submit(team, [members["user-0"]])
        self.assertEqual("team_member_remove_manager", caught.exception.code)

    def test_authentication_failure_never_records_remote_write_intent(self):
        team, members = self.team_members()
        submitted = self.submit(team, [members["user-1"]])
        remote = _RemoveRemote()
        remote.auth_failed = True
        self.assertEqual("failed", self.drive(submitted, remote)["status"])
        child = self.child(submitted["task_id"], "team_member_remove")
        run = operations.get_run(child["last_run_id"])
        self.assertNotIn("remote_intent", run["data"])
        self.assertEqual("manager_verify", run["result_summary"]["stage"])
        self.assertEqual([], remote.deleted)

    def test_identity_changed_after_submission_is_not_removed(self):
        team, members = self.team_members()
        submitted = self.submit(team, [members["user-1"]])
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {postgres.qualified('team_members')} SET remote_user_id=%s WHERE id=%s",
                        ("changed-user", members["user-1"]["id"]))
        remote = _RemoveRemote()
        self.assertEqual("failed", self.drive(submitted, remote)["status"])
        self.assertEqual([], remote.calls)

    def test_individual_failure_keeps_later_member_and_original_target_list(self):
        team, members = self.team_members()
        submitted = self.submit(team, [members["user-1"], members["user-2"]])
        remote = _RemoveRemote()
        remote.unknown.add("user-1")
        result = self.drive(submitted, remote)
        self.assertEqual("partial_success", result["status"])
        self.assertEqual(["user-1", "user-2"], remote.deleted)
        self.assertEqual(1, result["result_summary"]["success_count"])

    def test_startup_recovery_preserves_fixed_members_and_uses_manager(self):
        team, members = self.team_members()
        submitted = self.submit(team, [members["external"], members["user-1"]])
        self.interrupt(int(submitted["run_id"]))
        self.execution.reconcile_execution_projections(recover=True)
        task = operations.get_task(int(submitted["task_id"]))
        recovered = {**submitted, "run_id": task["last_run_id"]}
        self.assertNotEqual(int(submitted["run_id"]), recovered["run_id"])
        remote = _RemoveRemote()
        self.assertEqual("success", self.drive(recovered, remote)["status"])
        self.assertEqual([(self.accounts[0], "external"), (self.accounts[0], "user-1")], remote.calls)

    def test_cancel_before_execution_never_authenticates_or_removes(self):
        team, members = self.team_members()
        submitted = self.submit(team, [members["user-1"]])
        self.execution.cancel_task(operations.get_task(int(submitted["task_id"])))
        remote = _RemoveRemote()
        with patch.object(member_remove, "remove_member", side_effect=remote):
            self.run_task("team_member_remove", int(submitted["run_id"]))
        self.assertEqual([], remote.calls)
        self.assertEqual("joined", self.store.get_member(team["id"], members["user-1"]["id"])["membership_state"])


class _RemoveRemote:
    def __init__(self):
        self.calls, self.deleted = [], []
        self.absent, self.unknown = set(), set()
        self.auth_failed = False

    def __call__(self, adapter, manager_id, workspace_id, remote_id, *, email=None,
                 on_authenticated=None, before_remove=None):
        self.calls.append((manager_id, remote_id))
        if self.auth_failed:
            raise TeamError("team_auth_network_failed", "替身认证网络失败")
        if on_authenticated:
            on_authenticated()
        already = remote_id in self.absent
        if not already:
            if before_remove:
                before_remove()
            self.deleted.append(remote_id)
            self.absent.add(remote_id)
            if remote_id in self.unknown:
                raise TeamError("team_member_remove_unconfirmed", "替身移出响应不明")
        return {"workspace_id": workspace_id, "manager_account_id": manager_id, "remote_user_id": remote_id,
                "verified": True, "already_removed": already, "checked_at": datetime.now(timezone.utc).isoformat()}
