"""按场景拆分的回归用例；由原测试类组合并收集。"""
from __future__ import annotations
from copy import deepcopy
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import patch
from flask import Flask
import pytest
from core.teams import execution_common
from core.operations import task_gateway
from core.storage.operations import store as operations
from core.teams import service
from core.teams.errors import TeamError
from core.teams.validation import validate_payload
from tests.support_pg import PostgresTestCase
from tests.teams import test_execution as execution_fixture
from tests.storage_support import member_roles_dbfacts1
from tests.teams.member_roles_remote_fixture import _RoleRemote


class TeamMemberRoleTestsCases1:
    def test_acceptance_deduplicates_fixed_external_members_and_reuses_receipt(self):
        team, members = self.team_members()
        selected = [members["external-one"], members["external-one"]]
        first = self.submit(team, selected)
        second = self.submit(team, selected)
        self.assertEqual(first, second)
        run = operations.get_run(int(first["run_id"]))
        self.assertIsNone(run["account_id"])
        self.assertEqual([members["external-one"]["id"]], [
            item["member_id"] for page in run["data"].get("member_pages", {}).values() for item in page
        ])
        self.assertEqual(team["manager_revision"], run["data"]["manager_revision"])
        with self.assertRaises(TeamError) as caught:
            self.submit(team, [members["external-two"]])
        self.assertEqual("idempotency_conflict", caught.exception.code)


    def test_more_than_120_members_survive_acceptance_and_manual_retry(self):
        team, members = self.team_members()
        remote_members = [{"remote_user_id": f"bulk-{index}", "email": f"bulk-{index}@example.test",
                           "role": "member"} for index in range(121)]
        self.store.apply_sync_snapshot(
            team["id"], workspace_id=team["workspace_id"], manager_account_id=self.accounts[0],
            manager_revision=team["manager_revision"], members=remote_members,
            members_complete=False, invitations_complete=False,
        )
        selected = []
        for page in (1, 2):
            selected.extend(self.store.list_members(team["id"], {
                "q": "bulk-", "page": page, "page_size": 100,
            })["items"])
        self.assertEqual(121, len(selected))
        submission = self.submit(team, selected)
        self.interrupt(int(submission["run_id"]))
        retry = self.execution.retry_task(
            operations.get_task(int(submission["task_id"])), request_key="member-role-bulk-retry-key-0001",
        )
        for run_id in (submission["run_id"], retry["run_id"]):
            run = operations.get_run(int(run_id))
            saved_ids = [item["member_id"] for page in run["data"].get("member_pages", {}).values()
                         for item in page]
            self.assertEqual([item["id"] for item in selected], saved_ids)


    def test_external_member_role_success_preserves_complete_team_snapshot(self):
        team, members = self.team_members()
        submission = self.submit(team, [members["external-one"]])
        remote = _RoleRemote(members)
        result = self.drive(submission, remote)
        self.assertEqual("success", result["status"], result)
        row = self.store.get_member(team["id"], members["external-one"]["id"])
        self.assertEqual("admin", row["role"])
        self.assertIsNone(row["account_id"])
        saved_team = self.store.get_team(team["id"])
        self.assertEqual(team["last_sync_status"], saved_team["last_sync_status"])
        self.assertEqual(team["last_synced_at"], saved_team["last_synced_at"])
        self.assertTrue(saved_team["members_complete"])
        self.assertEqual(["external-one"], remote.calls)
        child = self.child(int(submission["task_id"]), "team_member_roles")
        run = operations.get_run(child["last_run_id"])
        self.assertNotIn("members", run["data"])
        self.assertNotIn("role_results", run["data"])
        self.assertEqual("confirmed", run["data"]["remote_intent"]["receipt_state"])
        self.assertEqual("confirmed", run["data"]["remote_receipt"]["receipt_state"])


    def test_unknown_first_item_continues_later_member_and_manual_retry_is_allowed(self):
        team, members = self.team_members()
        submission = self.submit(team, [members["external-one"], members["external-two"]])
        remote = _RoleRemote(members)
        remote.unknown.add("external-one")
        result = self.drive(submission, remote)
        self.assertEqual("partial_success", result["status"], result)
        self.assertEqual(1, result["result_summary"]["success_count"])
        self.assertEqual(1, result["result_summary"]["failed_count"])
        self.assertEqual(["external-one", "external-two"], remote.calls)
        self.assertEqual("admin", self.store.get_member(team["id"], members["external-two"]["id"])["role"])
        remote.unknown.clear()
        retry = self.execution.retry_task(
            operations.get_task(int(submission["task_id"])), request_key="member-role-retry-key-0001",
        )
        self.assertNotEqual(int(submission["run_id"]), int(retry["run_id"]))
        self.assertEqual("success", self.drive(retry, remote)["status"])
        self.assertEqual(["external-one", "external-two", "external-one", "external-two"], remote.calls)


    def test_role_progress_shows_real_member_child_results_and_limits_retry_to_selected_run(self):
        team, members = self.team_members()
        submission = self.submit(team, [members["external-one"], members["external-two"]])
        remote = _RoleRemote(members)
        remote.rejected.add("external-one")
        self.assertEqual("partial_success", self.drive(submission, remote)["status"])
        first = operations.get_run_progress(int(submission["task_id"]), int(submission["run_id"]), public_status=True)
        children = first["outcome"]["child_tasks"]
        self.assertTrue(first["outcome"]["is_coordinator"])
        self.assertEqual(2, len(children))
        self.assertEqual(["failed", "success"], [item["status"] for item in children])
        self.assertEqual(["friend-one@example.test", "friend-two@example.test"], [item["label"] for item in children])
        self.assertTrue(children[0]["error_info"])
        remote.rejected.clear()
        retry = self.execution.retry_task(
            operations.get_task(int(submission["task_id"])), request_key="member-role-progress-retry-key-0001",
        )
        self.assertEqual("success", self.drive(retry, remote)["status"])
        current = operations.get_run_progress(int(submission["task_id"]), int(retry["run_id"]))
        historic = operations.get_run_progress(int(submission["task_id"]), int(submission["run_id"]))
        self.assertEqual(["success", "success"], [item["status"] for item in current["outcome"]["child_tasks"]])
        self.assertEqual(children, historic["outcome"]["child_tasks"])
        self.assertNotEqual(children[0]["task_id"], current["outcome"]["child_tasks"][0]["task_id"])
        child = children[0]
        detail = operations.get_run_progress(child["task_id"], child["run_id"])
        self.assertEqual([], detail["outcome"]["child_tasks"])
        self.assertFalse(detail["outcome"]["is_coordinator"])


    def test_role_progress_preserves_more_than_120_real_child_tasks(self):
        parent = operations.create_runtime_task(
            task_type="team_member_roles", account_id=None, email="", source_system="team_management",
            source_id="role-progress-parent", team_id=41,
            data={"team_id": 41, "workspace_id": "progress-workspace", "manager_account_id": 1,
                  "manager_revision": 1, "role": "admin"},
        )
        member_roles_dbfacts1.facts_role_progress_preserves_more_than_120_real_child_tasks_1(parent)
        progress = operations.get_run_progress(parent["id"], parent["run"]["id"])
        self.assertEqual(121, len(progress["outcome"]["child_tasks"]))
        self.assertEqual("成员 #121", progress["outcome"]["child_tasks"][-1]["label"])


    def test_known_thirty_day_rejection_continues_and_stays_classified(self):
        team, members = self.team_members()
        submission = self.submit(team, [members["external-one"], members["external-two"]])
        remote = _RoleRemote(members)
        remote.rejected.add("external-one")
        result = self.drive(submission, remote)
        self.assertEqual("partial_success", result["status"], result)
        self.assertEqual("team_role_change_too_early", result["result_summary"]["error_code"])
        self.assertEqual(["external-one", "external-two"], remote.calls)


    def test_busy_manager_waits_without_losing_accepted_member_selection(self):
        team, members = self.team_members()
        busy = task_gateway.submit_durable_operation(
            task_type="live_check", account_id=self.accounts[0], email="execution-0@example.test",
            source_system="synthetic_service", source_id="member-role-busy", dispatch=False,
        )
        submission = self.submit(team, [members["external-one"]])
        waiting = self.run_task("team_member_roles", int(submission["run_id"]))
        self.assertEqual("deferred", waiting["status"])
        self.assertEqual("waiting_account", waiting["reason"])
        operations.request_run_cancel(busy["run_id"])
        self.assertEqual("success", self.drive(submission, _RoleRemote(members))["status"])


    def test_current_manager_demotion_is_classified_before_remote_submission(self):
        team, members = self.team_members()
        with self.assertRaises(TeamError) as caught:
            self.submit(team, [members["owner"]], role="member")
        self.assertEqual("team_role_change_manager_demotion", caught.exception.code)


    def test_manager_revision_change_fails_fixed_task_without_using_new_manager(self):
        team, members = self.team_members()
        submission = self.submit(team, [members["external-one"]])
        member_roles_dbfacts1.facts_manager_revision_change_fails_fixed_task_without_using_new_manager_2(team)
        remote = _RoleRemote(members)
        result = self.drive(submission, remote)
        self.assertEqual("failed", result["status"], result)
        self.assertEqual("team_role_change_manager_changed", result["result_summary"]["error_code"])
        self.assertEqual([], remote.calls)


    def test_manager_change_during_remote_keeps_receipt_without_writing_new_identity(self):
        team, members = self.team_members()
        submission = self.submit(team, [members["external-one"]])
        remote = _RoleRemote(members)

        def change_manager():
            member_roles_dbfacts1.facts_manager_change_during_remote_keeps_receipt_without_writing_new_identity_4(team)

        remote.after_remote = change_manager
        result = self.drive(submission, remote)
        self.assertEqual("failed", result["status"], result)
        self.assertEqual("member", self.store.get_member(team["id"], members["external-one"]["id"])["role"])
        observed_3_1 = member_roles_dbfacts1.facts_manager_change_during_remote_keeps_receipt_without_writing_new_identity_3(team)
        self.assertEqual(1, observed_3_1)


    def test_interrupted_child_restarts_and_finishes_same_fixed_member(self):
        team, members = self.team_members()
        submission = self.submit(team, [members["external-one"]])
        self.run_task("team_member_roles", int(submission["run_id"]))
        original = self.child(int(submission["task_id"]), "team_member_roles")
        self.interrupt(original["last_run_id"])
        self.ready(submission["run_id"])
        result = self.run_task("team_member_roles", int(submission["run_id"]))
        self.assertEqual("deferred", result["status"])
        newer = self.child(int(submission["task_id"]), "team_member_roles")
        self.assertNotEqual(original["last_run_id"], newer["last_run_id"])
        self.assertEqual("success", self.drive(submission, _RoleRemote(members))["status"])


    def test_interrupted_parent_keeps_completed_members_and_continues_remaining_selection(self):
        team, members = self.team_members()
        submission = self.submit(team, [members["external-one"], members["external-two"]])
        remote = _RoleRemote(members)
        self.run_task("team_member_roles", int(submission["run_id"]))
        first = self.child(int(submission["task_id"]), "team_member_roles")
        with patch.object(execution_common, "remote_adapter", return_value=remote):
            self.assertEqual("success", self.run_task("team_member_roles", first["last_run_id"])["status"])
        self.interrupt(int(submission["run_id"]))
        self.execution.reconcile_execution_projections(recover=True)
        parent = operations.get_task(int(submission["task_id"]))
        self.assertNotEqual(int(submission["run_id"]), parent["last_run_id"])
        result = self.drive({**submission, "run_id": parent["last_run_id"]}, remote)
        self.assertEqual("success", result["status"], result)
        self.assertEqual(2, result["result_summary"]["success_count"])
        self.assertEqual(["external-one", "external-two"], remote.calls)


    def test_restart_reuses_child_committed_before_first_parent_deferral(self):
        team, members = self.team_members()
        submission = self.submit(team, [members["external-one"]])
        original_run = int(submission["run_id"])
        fixed = {"member_id": members["external-one"]["id"], "remote_user_id": "external-one"}
        child = self.execution.enqueue_operation(None, "team_member_roles", {
            "team_id": team["id"], "workspace_id": team["workspace_id"],
            "manager_account_id": self.accounts[0], "manager_revision": team["manager_revision"],
            "role": "admin", "member": fixed, "identity_child": True,
            "parent_task_id": int(submission["task_id"]), "coordinator_run_id": original_run,
            "coordinator_task_id": int(submission["task_id"]),
            "source_id": f"team:member-role:{original_run}:{fixed['member_id']}",
        })
        self.interrupt(original_run)
        self.execution.reconcile_execution_projections(recover=True)
        parent = operations.get_task(int(submission["task_id"]))
        result = self.drive({**submission, "run_id": parent["last_run_id"]}, _RoleRemote(members))
        self.assertEqual("success", result["status"], result)
        self.assertEqual(child["task_id"], result["result_summary"]["item_pages"]["0"][0]["task_id"])
