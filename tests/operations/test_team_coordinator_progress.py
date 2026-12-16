"""Team 主任务按所选执行读取内部子任务，保持轮次和身份边界。"""
from core import operation_task_store as operations
from core.operations import query_service
from tests.operations import test_team_child_progress as progress_fixture
from tests.storage_support import team_coordinator_progress_facts as fixture
from tests.storage_support.operations_readonly import reader_scope, trace_read_statements
from tests.support_pg import PostgresTestCase


class TeamCoordinatorProgressTests(PostgresTestCase):
    setUp = progress_fixture.TeamChildProgressTests.setUp
    tearDown = progress_fixture.TeamChildProgressTests.tearDown

    def parent(self, kind="team_sync"):
        team_id = None if kind == "team_probe" else 41
        return operations.create_runtime_task(task_type=kind, account_id=None, email="", team_id=team_id,
            source_system="team_management", trigger="test", data={
                "team_id": team_id, "probe_id": 61 if kind == "team_probe" else None,
                "manager_account_id": 71, "manager_revision": 3,
                **({"request_id": 51} if kind == "team_join_request" else {}),
            })

    def identity_child(self, parent, *, manager_revision=3):
        return operations.create_runtime_task(task_type=parent["task_type"], account_id=None,
            email="", team_id=parent.get("team_id"), parent_task_id=parent["id"],
            source_system="team_management", trigger="test", data={
                "team_id": parent.get("team_id"), "probe_id": parent["run"]["data"].get("probe_id"),
                "manager_account_id": 71, "manager_revision": manager_revision, "identity_child": True,
                "coordinator_task_id": parent["id"], "coordinator_run_id": parent["run"]["id"],
            })

    def join_child(self, parent, *, invitation_id=101, parent_run_id=None, team_id=41):
        return operations.create_runtime_task(task_type="team_join", account_id=None,
            email="", team_id=team_id, parent_task_id=parent["id"], source_system="team_management",
            trigger="test", data={"team_id": team_id, "invitation_id": invitation_id,
                "parent_run_id": parent_run_id or parent["run"]["id"], "request_id": 51})

    def progress(self, parent):
        return query_service.get_run_progress(parent["id"], parent["run"]["id"])

    def test_workspace_actions_show_exact_identity_child_and_not_nested_children(self):
        for kind in ("team_probe", "team_sync", "team_reverify"):
            with self.subTest(kind=kind):
                parent = self.parent(kind)
                child = self.identity_child(parent)
                fixture.bind_identity(parent, child)
                progress = self.progress(parent)
                self.assertTrue(progress["outcome"]["is_coordinator"])
                view = progress["outcome"]["child_tasks"][0]
                self.assertEqual((child["id"], child["run"]["id"], True),
                                 (view["task_id"], view["run_id"], view["available"]))
                self.assertFalse(self.progress(child)["outcome"]["is_coordinator"])
                self.assertEqual([], self.progress(child)["outcome"]["child_tasks"])

    def test_identity_reference_does_not_follow_latest_child_or_parent_run(self):
        parent = self.parent()
        child = self.identity_child(parent)
        fixture.bind_identity(parent, child)
        operations.finish_run(child["run"]["id"], status="failed")
        operations.retry_runtime_task(child["id"])
        operations.finish_run(parent["run"]["id"], status="failed")
        next_run = operations.retry_runtime_task(parent["id"])
        next_parent = {**parent, "run": next_run}
        next_child = self.identity_child(next_parent)
        fixture.bind_identity(next_parent, next_child)
        self.assertEqual(child["run"]["id"], self.progress(parent)["outcome"]["child_tasks"][0]["run_id"])
        self.assertEqual(next_child["run"]["id"],
                         self.progress(next_parent)["outcome"]["child_tasks"][0]["run_id"])

    def test_identity_misbound_round_team_or_manager_is_unavailable(self):
        for invalid in ({"coordinator_run_id": 999999}, {"coordinator_task_id": 999999},
                        {"team_id": 42}, {"manager_revision": 2}, {"identity_child": False}):
            with self.subTest(invalid=invalid):
                parent = self.parent()
                child = self.identity_child(parent)
                fixture.bind_identity(parent, child)
                fixture.patch_run_data(child["run"]["id"], invalid)
                self.assertEqual([{"task_id": child["id"], "run_id": child["run"]["id"],
                    "task_type": "team_sync", "available": False}],
                    self.progress(parent)["outcome"]["child_tasks"])

    def test_legitimate_manager_change_uses_selected_child_identity(self):
        parent = self.parent()
        child = self.identity_child(parent, manager_revision=4)
        fixture.bind_identity(parent, child)
        self.assertTrue(self.progress(parent)["outcome"]["child_tasks"][0]["available"])

    def test_empty_reference_stays_empty_and_partial_reference_stays_unavailable(self):
        parent = self.parent()
        self.assertEqual([], self.progress(parent)["outcome"]["child_tasks"])
        fixture.patch_run_data(parent["run"]["id"], {"identity_run_id": 999999})
        self.assertEqual([{"task_id": None, "run_id": 999999, "task_type": "team_sync", "available": False}],
                         self.progress(parent)["outcome"]["child_tasks"])

    def test_join_request_keeps_accepted_and_reused_exact_runs(self):
        parent = self.parent("team_join_request")
        accepted = self.join_child(parent)
        other_parent = self.parent("team_join_request")
        reused = self.join_child(other_parent, invitation_id=102)
        fixture.prepare_join_request(parent, [(accepted, "accepted"), (reused, "reused")])
        operations.finish_run(accepted["run"]["id"], status="failed")
        operations.retry_runtime_task(accepted["id"])
        progress = self.progress(parent)
        self.assertTrue(progress["outcome"]["is_coordinator"])
        self.assertEqual([(accepted["id"], accepted["run"]["id"]), (reused["id"], reused["run"]["id"])],
                         [(item["task_id"], item["run_id"]) for item in progress["outcome"]["child_tasks"]])
        self.assertTrue(all(item["available"] for item in progress["outcome"]["child_tasks"]))
        self.assertEqual([], self.progress(other_parent)["outcome"]["child_tasks"])

    def test_join_request_rejects_wrong_round_invitation_or_team(self):
        parent = self.parent("team_join_request")
        child = self.join_child(parent)
        fixture.prepare_join_request(parent, [(child, "accepted")])
        for invalid in ({"parent_run_id": 999999}, {"invitation_id": 102}, {"team_id": 42}):
            with self.subTest(invalid=invalid):
                fixture.patch_run_data(child["run"]["id"], {
                    "parent_run_id": parent["run"]["id"], "invitation_id": 101, "team_id": 41, **invalid})
                self.assertFalse(self.progress(parent)["outcome"]["child_tasks"][0]["available"])

    def test_join_request_reads_all_fixed_children_in_readonly_transaction(self):
        parent = self.parent("team_join_request")
        children = [self.join_child(parent, invitation_id=1000 + index) for index in range(61)]
        fixture.prepare_join_request(parent, [(child, "accepted") for child in children])
        with reader_scope(readonly=True), trace_read_statements() as statements:
            progress = self.progress(parent)
        self.assertEqual(61, len(progress["outcome"]["child_tasks"]))
        self.assertTrue(all(item["read_only"] for item in statements))
        self.assertLess(len(statements), 20)
        before = progress["revision"]
        operations.finish_run(children[-1]["run"]["id"], status="failed")
        self.assertNotEqual(before, self.progress(parent)["revision"])
