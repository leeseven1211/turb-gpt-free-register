"""按场景拆分的回归用例；由原测试类组合并收集。"""
from __future__ import annotations
from contextlib import nullcontext
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import patch
from flask import Flask
import pytest
from core.auth.state_machine import CancellationRequested
from core.operations import task_gateway
from core.operations.runtime import OperationAccountDeactivated, OperationCancelled
from core.storage.operations import store as operations
from core.teams import execution_common, member_leave, service
from core.teams.errors import TeamError
from core.teams.validation import validate_payload
from tests.support_pg import PostgresTestCase
from tests.teams import test_execution as execution_fixture
from tests.storage_support import team_registration_records
from tests.storage_support import member_leaves_dbfacts1
from tests.teams.member_leaves_remote_fixture import _LeaveRemote


class TeamMemberLeaveTestsCases1:
    def test_member_uses_own_account_when_manager_is_deactivated_and_releases_ownership(self):
        team, members = self.team_members()
        team_registration_records.update_account( self.accounts[0], {"account_status": "deactivated"})
        submission = self.submit(team, [members["user-1"]])
        replay = self.submit(team, [members["user-1"]])
        self.assertEqual(submission, replay)
        remote = _LeaveRemote()
        result = self.drive(submission, remote)
        self.assertEqual("success", result["status"], result)
        self.assertEqual([self.accounts[1]], remote.calls)
        self.assertEqual("left", self.store.get_member(team["id"], members["user-1"]["id"])["membership_state"])
        observed_1_1 = member_leaves_dbfacts1.facts_member_uses_own_account_when_manager_is_deactivated_and_releases_ownership_1(self.accounts)
        self.assertEqual(0, observed_1_1)
        child = self.child(int(submission["task_id"]), "team_member_leave")
        self.assertEqual(self.accounts[1], child["account_id"])


    def test_unknown_item_continues_later_member_and_retry_reconciles_both(self):
        team, members = self.team_members()
        submission = self.submit(team, [members["user-1"], members["user-2"]])
        remote = _LeaveRemote()
        remote.unknown.add(self.accounts[1])
        result = self.drive(submission, remote)
        self.assertEqual("partial_success", result["status"], result)
        self.assertEqual([self.accounts[1], self.accounts[2]], remote.calls)
        remote.unknown.clear()
        retried = self.execution.retry_task(
            operations.get_task(int(submission["task_id"])), request_key="member-leave-retry-request-0001",
        )
        self.assertEqual("success", self.drive(retried, remote)["status"])
        self.assertEqual([self.accounts[1], self.accounts[2], self.accounts[1]], remote.calls)


    def test_authentication_failure_has_no_leave_write_intent_or_unknown_result(self):
        team, members = self.team_members()
        submission = self.submit(team, [members["user-1"]])
        remote = _LeaveRemote()
        remote.auth_failed.add(self.accounts[1])
        result = self.drive(submission, remote)
        self.assertEqual("failed", result["status"], result)
        child = self.child(int(submission["task_id"]), "team_member_leave")
        run = operations.get_run(child["last_run_id"])
        self.assertEqual("failed", run["status"], run)
        self.assertEqual("member_auth", run["result_summary"]["stage"])
        self.assertEqual("team_auth_network_failed", run["result_summary"]["error_code"])
        parent = operations.get_run(submission["run_id"])
        causes = parent["diagnostic"]["related_causes"]
        child_facts = [run["diagnostic"]["primary"], *run["diagnostic"]["issues"]]
        self.assertCountEqual([cause["reason_code"] for cause in causes],
                              {fact["reason_code"] for fact in child_facts})
        for cause in causes:
            self.assertEqual("child", cause["relation"])
            self.assertEqual(str(child["id"]), cause["task_id"])
            self.assertEqual(str(run["id"]), cause["run_id"])
            self.assertEqual(run["diagnostic_revision"], cause["diagnostic_revision"])
        self.assertEqual(run["diagnostic"]["primary"]["reason_code"],
                         parent["diagnostic"]["aggregate"]["reason_groups"][0]["reason_code"])
        self.assertEqual(1, parent["diagnostic"]["aggregate"]["reason_groups"][0]["count"])
        self.assertNotIn("remote_intent", run["data"])
        self.assertNotIn("remote_receipt", run["data"])
        self.assertNotEqual("request_unknown", run["result_summary"].get("outcome"))
        member = self.store.get_member(team["id"], members["user-1"]["id"])
        self.assertEqual("joined", member["membership_state"])


    def test_read_precheck_failure_has_no_leave_write_intent(self):
        team, members = self.team_members()
        submission = self.submit(team, [members["user-1"]])
        remote = _LeaveRemote()
        remote.state_check_failed.add(self.accounts[1])
        self.assertEqual("failed", self.drive(submission, remote)["status"])
        child = self.child(int(submission["task_id"]), "team_member_leave")
        run = operations.get_run(child["last_run_id"])
        self.assertEqual("failed", run["status"], run)
        self.assertEqual("state_check", run["result_summary"]["stage"])
        self.assertNotIn("remote_intent", run["data"])
        self.assertNotEqual("request_unknown", run["result_summary"].get("outcome"))


    def test_complete_remote_absence_records_read_intent_and_releases_local_binding(self):
        team, members = self.team_members()
        submission = self.submit(team, [members["user-1"]])
        remote = _LeaveRemote()
        remote.already_left.add(self.accounts[1])
        self.assertEqual("success", self.drive(submission, remote)["status"])
        child = self.child(int(submission["task_id"]), "team_member_leave")
        run = operations.get_run(child["last_run_id"])
        self.assertEqual("read", run["data"]["remote_intent"]["kind"])
        self.assertEqual("team_member_leave_reconcile", run["data"]["remote_intent"]["action"])
        self.assertEqual("confirmed", run["data"]["remote_receipt"]["receipt_state"])
        member = self.store.get_member(team["id"], members["user-1"]["id"])
        self.assertEqual("left", member["membership_state"])


    def test_confirmed_remote_receipt_repairs_local_writeback_without_second_remote_call(self):
        team, members = self.team_members()
        submission = self.submit(team, [members["user-1"]])
        remote = _LeaveRemote()
        with patch.object(self.store, "apply_member_leave_receipt",
                          side_effect=TeamError("team_store_unavailable", "测试写回暂不可用", retryable=True)):
            failed = self.drive(submission, remote)
            self.assertEqual("failed", failed["status"])
            self.assertTrue(failed["result_summary"]["item_pages"]["0"][0]["remote_left"])
        retry = self.execution.retry_task(
            operations.get_task(int(submission["task_id"])), request_key="member-leave-local-repair-0001",
        )
        self.assertEqual("success", self.drive(retry, remote)["status"])
        self.assertEqual([self.accounts[1]], remote.calls)


    def test_confirmed_receipt_can_repair_after_actor_is_marked_deactivated(self):
        team, members = self.team_members()
        submission = self.submit(team, [members["user-1"]])
        remote = _LeaveRemote()
        with patch.object(self.store, "apply_member_leave_receipt",
                          side_effect=TeamError("team_store_unavailable", "测试写回暂不可用", retryable=True)):
            self.assertEqual("failed", self.drive(submission, remote)["status"])
        team_registration_records.update_account( self.accounts[1], {"account_status": "deactivated"})
        retry = self.execution.retry_task(
            operations.get_task(int(submission["task_id"])), request_key="member-leave-dead-local-repair-0001",
        )
        self.assertEqual("success", self.drive(retry, remote)["status"])
        self.assertEqual([self.accounts[1]], remote.calls)


    def test_current_manager_and_unlinked_member_have_clear_acceptance_errors(self):
        team, members = self.team_members()
        for remote_id, code in (("user-0", "team_member_leave_manager"), ("external", "team_member_leave_unlinked")):
            with self.assertRaises(TeamError) as caught:
                self.submit(team, [members[remote_id]])
            self.assertEqual(code, caught.exception.code)


    def test_dead_actor_is_recorded_as_one_failed_item_and_other_member_continues(self):
        team, members = self.team_members()
        submission = self.submit(team, [members["user-1"], members["user-2"]])
        team_registration_records.update_account( self.accounts[1], {"account_status": "deactivated"})
        remote = _LeaveRemote()
        result = self.drive(submission, remote)
        self.assertEqual("partial_success", result["status"], result)
        self.assertEqual([self.accounts[2]], remote.calls)
        progress = operations.get_run_progress(int(submission["task_id"]), int(submission["run_id"]))
        self.assertEqual(["failed", "success"], [item["status"] for item in progress["outcome"]["child_tasks"]])


    def test_other_manager_revision_change_does_not_block_member_self_leave(self):
        team, members = self.team_members()
        submission = self.submit(team, [members["user-1"]])
        member_leaves_dbfacts1.facts_other_manager_revision_change_does_not_block_member_self_leave_2(self.accounts, team)
        self.assertEqual("success", self.drive(submission, _LeaveRemote())["status"])


    def test_already_left_member_can_submit_again_and_reuses_confirmed_leave_fact(self):
        team, members = self.team_members()
        remote = _LeaveRemote()
        first = self.submit(team, [members["user-1"]])
        self.assertEqual("success", self.drive(first, remote)["status"])
        second = self.submit(team, [members["user-1"]], key="member-leave-second-request-0001")
        self.assertEqual("success", self.drive(second, remote)["status"])
        self.assertEqual([self.accounts[1]], remote.calls)


    def test_rejoined_member_does_not_reuse_the_previous_leave_receipt(self):
        team, members = self.team_members()
        remote = _LeaveRemote()
        first = self.submit(team, [members["user-1"]])
        self.assertEqual("success", self.drive(first, remote)["status"])
        self.store.apply_sync_snapshot(
            team["id"], workspace_id=team["workspace_id"], manager_account_id=self.accounts[0],
            manager_revision=team["manager_revision"], members=[{
                "remote_user_id": "user-1", "account_id": self.accounts[1],
                "email": "execution-1@example.test", "role": "member",
            }], members_complete=False, invitations_complete=False,
        )
        second = self.submit(team, [members["user-1"]], key="member-leave-after-rejoin-request-0001")
        self.assertEqual("success", self.drive(second, remote)["status"])
        self.assertEqual([self.accounts[1], self.accounts[1]], remote.calls)


    def test_pending_invitation_preserves_occupancy_but_does_not_block_remote_leave(self):
        team, members = self.team_members()
        member_leaves_dbfacts1.facts_pending_invitation_preserves_occupancy_but_does_not_block_remote_leave_3(self.accounts, team)
        remote = _LeaveRemote()
        result = self.drive(self.submit(team, [members["user-1"]]), remote)
        self.assertEqual("partial_success", result["status"], result)
        self.assertEqual([self.accounts[1]], remote.calls)
        item = result["result_summary"]["item_pages"]["0"][0]
        self.assertFalse(item["local_binding_released"])
        self.assertEqual("team_member_leave_invitation_active", item["error_code"])


    def test_restart_reuses_child_committed_before_parent_deferral(self):
        team, members = self.team_members()
        submission = self.submit(team, [members["user-1"]])
        run_id = int(submission["run_id"])
        child = self.execution.enqueue_operation(None, "team_member_leave", {
            "team_id": team["id"], "workspace_id": team["workspace_id"],
            "manager_account_id": team["manager_account_id"], "manager_revision": team["manager_revision"],
            "account_id": self.accounts[1], "member": {
                "member_id": members["user-1"]["id"], "account_id": self.accounts[1], "remote_user_id": "user-1",
            }, "identity_child": True, "parent_task_id": int(submission["task_id"]),
            "coordinator_run_id": run_id, "source_id": f"team:member-leave:{run_id}:{members['user-1']['id']}",
        })
        self.interrupt(run_id)
        self.execution.reconcile_execution_projections(recover=True)
        parent = operations.get_task(int(submission["task_id"]))
        result = self.drive({**submission, "run_id": parent["last_run_id"]}, _LeaveRemote())
        self.assertEqual("success", result["status"], result)
        self.assertEqual(child["task_id"], result["result_summary"]["item_pages"]["0"][0]["task_id"])


    def test_interrupted_confirmed_child_repairs_after_actor_stops_and_continues_batch(self):
        team, members = self.team_members()
        submission = self.submit(team, [members["user-1"], members["user-2"]])
        remote = _LeaveRemote()
        self.run_task("team_member_leave", int(submission["run_id"]))
        child = self.child(int(submission["task_id"]), "team_member_leave")
        with patch.object(execution_common, "remote_adapter", return_value=remote), patch.object(
            self.store, "apply_member_leave_receipt",
            side_effect=TeamError("team_store_unavailable", "测试写回暂不可用", retryable=True),
        ):
            self.run_task("team_member_leave", child["last_run_id"])
        self.interrupt(child["last_run_id"])
        team_registration_records.update_account( self.accounts[1], {"account_status": "deactivated"})
        result = self.drive(submission, remote)
        self.assertEqual("success", result["status"], result)
        self.assertEqual(2, len(result["result_summary"]["item_pages"]["0"]))
        self.assertEqual([self.accounts[1], self.accounts[2]], remote.calls)


    def test_before_leave_account_deactivation_propagates_without_delete_or_unknown_receipt(self):
        signal = OperationAccountDeactivated("退出认证期间账号已由其他执行确认停用")
        context, data, remote, delete_calls, receipts, intent_attempts = self.before_leave_control_fixture(signal)
        with patch.object(execution_common, "remote_adapter", return_value=remote):
            with self.assertRaises(OperationAccountDeactivated) as caught:
                member_leave._execute_member(context, data)
        self.assertIs(signal, caught.exception)
        self.assertEqual(["team_member_leave"], intent_attempts)
        self.assertEqual([], delete_calls)
        self.assertEqual([], receipts)
