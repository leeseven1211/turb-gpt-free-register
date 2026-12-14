"""母号移除成员的固定目标进度、协调收口和回执门禁回归。"""
from __future__ import annotations

import json

from core import operation_task_store as operations
from core.storage import postgres
from tests.support_pg import PostgresTestCase
from tests.operations import test_team_child_progress as progress_fixture


class TeamMemberRemoveProgressTests(PostgresTestCase):
    setUp = progress_fixture.TeamChildProgressTests.setUp
    tearDown = progress_fixture.TeamChildProgressTests.tearDown

    def parent(self):
        return operations.create_runtime_task(
            task_type="team_member_remove", account_id=None, email="", team_id=41,
            source_system="team_management", trigger="test", data={
                "team_id": 41, "workspace_id": "workspace-test", "manager_account_id": 71,
                "manager_revision": 3,
                "member_pages": {"0": [{"member_id": 51, "remote_user_id": "external-user",
                                         "account_id": None}]},
            },
        )

    def child(self, parent, *, remote_user_id="external-user", manager_revision=3):
        return operations.create_runtime_task(
            task_type="team_member_remove", account_id=None, email="", team_id=41,
            parent_task_id=int(parent["id"]), source_system="team_management", trigger="test",
            data={"team_id": 41, "workspace_id": "workspace-test", "manager_account_id": 71,
                  "manager_revision": manager_revision, "identity_child": True,
                  "coordinator_run_id": parent["run"]["id"],
                  "member": {"member_id": 51, "remote_user_id": remote_user_id, "account_id": None}},
        )

    def progress(self, parent):
        return operations.get_run_progress(parent["id"], parent["run"]["id"])

    def test_external_member_progress_uses_fixed_target_and_leaves_parent_to_coordinator(self):
        parent = self.parent()
        child = self.child(parent)
        operations.append_runtime_event(child["run"]["id"], stage="member_remove", state="running",
                                        message="母号正在移出成员")
        operations.finish_run(child["run"]["id"], status="success", result_summary={"remote_removed": True})
        progress = self.progress(parent)
        self.assertTrue(progress["outcome"]["is_coordinator"])
        children = progress["outcome"]["child_tasks"]
        self.assertEqual(1, len(children))
        self.assertEqual((child["id"], child["run"]["id"], "51", "success"),
                         (children[0]["task_id"], children[0]["run_id"], children[0]["member_id"],
                          children[0]["status"]))
        self.assertEqual("queued", operations.get_task(parent["id"])["status"])
        self.assertFalse(self.progress(child)["outcome"]["is_coordinator"])

    def test_mismatched_manager_or_target_never_appears_as_selected_member_progress(self):
        parent = self.parent()
        self.child(parent, remote_user_id="other-user")
        self.child(parent, manager_revision=2)
        child = self.child(parent)
        with postgres.connect() as conn:
            conn.execute(f"UPDATE {postgres.qualified('operation_runs')} "
                         "SET data=jsonb_set(data,'{member,remote_user_id}','\"changed-run-user\"'::jsonb) "
                         "WHERE id=%s", (child["run"]["id"],))
        self.assertEqual([], self.progress(parent)["outcome"]["child_tasks"])

    def test_historic_parent_run_keeps_its_own_member_round(self):
        first = self.parent()
        first_child = self.child(first)
        operations.finish_run(first["run"]["id"], status="failed")
        second = {"id": first["id"], "run": operations.retry_runtime_task(first["id"])}
        second_child = self.child(second)
        self.assertEqual(first_child["run"]["id"], self.progress(first)["outcome"]["child_tasks"][0]["run_id"])
        self.assertEqual(second_child["run"]["id"], self.progress(second)["outcome"]["child_tasks"][0]["run_id"])

    def test_partial_result_requires_confirmed_removal_and_does_not_relax_other_task_types(self):
        for task_type, receipt, remote_removed, expected in (
            ("team_member_remove", "confirmed", True, "partial_success"),
            ("team_member_remove", "response_received", True, "attention_required"),
            ("team_member_remove", "confirmed", False, "attention_required"),
            ("live_check", "confirmed", True, "attention_required"),
        ):
            with self.subTest(task_type=task_type, receipt=receipt, remote_removed=remote_removed):
                task = operations.create_runtime_task(task_type=task_type, account_id=None, email="",
                    data={"remote_intent": {"kind": "remote_write", "action": "team_member_remove",
                                            "receipt_state": receipt}})
                result = operations.finish_run(task["run"]["id"], status="partial_success",
                    result_summary={"remote_removed": remote_removed, "local_binding_released": False})
                self.assertEqual(expected, result["status"])

    def test_confirmed_remote_write_success_still_requires_confirmed_receipt(self):
        for receipt, expected in (("confirmed", "success"), ("local_commit_required", "attention_required")):
            with self.subTest(receipt=receipt):
                task = self.parent()
                with postgres.connect() as conn:
                    conn.execute(f"UPDATE {postgres.qualified('operation_runs')} SET data=data || %s::jsonb "
                                 "WHERE id=%s", (json.dumps({"remote_intent": {"kind": "remote_write",
                                     "action": "team_member_remove", "receipt_state": receipt}}), task["run"]["id"]))
                result = operations.finish_run(task["run"]["id"], status="success",
                                               result_summary={"remote_removed": True})
                self.assertEqual(expected, result["status"])
