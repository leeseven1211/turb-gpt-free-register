"""Team 阶段以当前 Run 的远端回执与隔离数据库写回为准。"""
from unittest.mock import patch

from core.teams import execution_common
from core.storage.operations import store as operations
from tests.support_pg import PostgresTestCase
from tests.teams import test_execution as support


class TeamHandlerPhaseReportingTests(PostgresTestCase):
    setUp = support.TeamExecutionTests.setUp
    tearDown = support.TeamExecutionTests.tearDown
    bind = support.TeamExecutionTests.bind
    run_task = support.TeamExecutionTests.run_task
    run_identity = support.TeamExecutionTests.run_identity
    ready = support.TeamExecutionTests.ready
    child = support.TeamExecutionTests.child

    def states(self, task, stage):
        return [event["event_type"].removeprefix("stage.") for event in operations.list_task_events(
            task["id"], run_id=task["last_run_id"], limit=1000,
        )["items"] if event.get("stage") == stage and event.get("event_type", "").startswith("stage.")]

    def test_probe_return_closes_auth_discovery_and_permission_observation(self):
        probe = self.store.create_probe(manager_account_id=self.accounts[0])
        submitted = self.execution.enqueue_operation(None, "team_probe", {
            "probe_id": probe["id"], "manager_account_id": self.accounts[0], "request_key": "phase-probe",
        })
        with patch.object(execution_common, "remote_adapter", return_value=support._Remote(self.accounts)):
            result = self.run_identity("team_probe", submitted)
        self.assertEqual("success", result["status"])
        child = self.child(submitted["task_id"], "team_probe")
        for stage in ("manager_auth", "workspace_discovery", "permission_check"):
            self.assertEqual(["running", "success"], self.states(child, stage), stage)

    def test_sync_closes_manager_and_complete_state_before_persist(self):
        team = self.bind()
        submitted = self.execution.enqueue_operation(None, "team_sync", {"team_id": team["id"], "request_key": "phase-sync"})
        with patch.object(execution_common, "remote_adapter", return_value=support._Remote(self.accounts)):
            result = self.run_identity("team_sync", submitted)
        self.assertEqual("success", result["status"])
        child = self.child(submitted["task_id"], "team_sync")
        for stage in ("manager_verify", "state_check", "persist"):
            self.assertEqual(["running", "success"], self.states(child, stage), stage)

    def test_reverify_closes_manager_and_persist_from_confirmed_workspace(self):
        team = self.bind()
        submitted = self.execution.enqueue_operation(None, "team_reverify", {"team_id": team["id"], "request_key": "phase-reverify"})
        with patch.object(execution_common, "remote_adapter", return_value=support._Remote(self.accounts)):
            result = self.run_identity("team_reverify", submitted)
        self.assertEqual("success", result["status"])
        child = self.child(submitted["task_id"], "team_reverify")
        for stage in ("manager_verify", "persist"):
            self.assertEqual(["running", "success"], self.states(child, stage), stage)

    def test_probe_permission_rejection_is_not_promoted_by_run_success(self):
        probe = self.store.create_probe(manager_account_id=self.accounts[0])
        submitted = self.execution.enqueue_operation(None, "team_probe", {
            "probe_id": probe["id"], "manager_account_id": self.accounts[0], "request_key": "phase-probe-denied",
        })
        remote = support._Remote(self.accounts)
        original = remote.discover

        def discover(*args):
            result = original(*args)
            result["workspaces"][0].update(can_manage=False, permission_evidence={"reason_code": "team_permission_denied"})
            return result

        remote.discover = discover
        with patch.object(execution_common, "remote_adapter", return_value=remote):
            result = self.run_identity("team_probe", submitted)
        self.assertEqual("success", result["status"])
        child = self.child(submitted["task_id"], "team_probe")
        self.assertEqual(["running", "failed"], self.states(child, "permission_check"))

    def test_sync_partial_snapshot_does_not_confirm_complete_state(self):
        team = self.bind()
        submitted = self.execution.enqueue_operation(None, "team_sync", {"team_id": team["id"], "request_key": "phase-sync-partial"})
        remote = support._Remote(self.accounts)
        original = remote.snapshot

        def snapshot(*args):
            return {**original(*args), "invitations_complete": False}

        remote.snapshot = snapshot
        with patch.object(execution_common, "remote_adapter", return_value=remote):
            result = self.run_identity("team_sync", submitted)
        self.assertEqual("partial_success", result["status"])
        child = self.child(submitted["task_id"], "team_sync")
        self.assertEqual(["running", "failed"], self.states(child, "state_check"))
        self.assertEqual(["running", "success"], self.states(child, "persist"))

    def test_join_request_reports_local_acceptance_and_child_dispatch(self):
        team = self.bind()
        request = self.store.create_join_request(team["id"], targets=[{"account_id": self.accounts[1]}],
                                                 task_factory=self.execution.enqueue_operation)
        result = self.run_task("team_join_request", request["run_id"])
        self.assertEqual("deferred", result["status"])
        task = operations.get_task(request["task_id"])
        self.assertEqual(["running", "success"], self.states(task, "state_check"))
        self.assertIn("success", self.states(task, "dispatch"))

    def test_outbox_drain_reports_actual_round_before_deferral(self):
        submitted = self.execution.enqueue_operation(None, "team_outbox_drain", {"request_key": "phase-drain"})
        result = self.run_task("team_outbox_drain", submitted["run_id"])
        self.assertEqual("deferred", result["status"])
        task = operations.get_task(submitted["task_id"])
        self.assertEqual(["running", "skipped"], self.states(task, "dispatch"))
