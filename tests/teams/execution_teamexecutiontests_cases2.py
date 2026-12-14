"""按场景拆分的回归用例；由原测试类组合并收集。"""
from __future__ import annotations
import importlib
from contextlib import ExitStack
from unittest.mock import patch
from core import account_task_store
from core.teams import execution_common
from core.operations import task_gateway
from core.storage.operations import store as operations
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture
from tests.storage_support import team_registration_records
from tests.storage_support import execution_dbfacts1
from tests.teams.execution_remote_fixture import _Remote


class TeamExecutionTestsCases2:
    def test_verified_join_survives_auth_context_save_failure(self):
        team = self.bind()
        request = self.store.create_join_request(
            team["id"], targets=[{"account_id": self.accounts[1]}],
            task_factory=self.execution.enqueue_operation,
        )
        remote = _Remote(self.accounts)
        remote.joined = True
        with patch.object(execution_common, "remote_adapter", return_value=remote), patch.dict(
            "os.environ", {"TURB_CONFIG_ENCRYPTION_KEY": ""}
        ):
            self.run_task("team_join_request", request["run_id"])
            item = self.store.list_join_items(team["id"], request["id"])["items"][0]
            self.ready(item["run_id"])
            self.run_task("team_join", item["run_id"])
            invitation = self.store.get_invitation(team["id"], item["invitation_id"])
            accepted = self.execution.enqueue_operation(None, "team_accept", {
                "team_id": team["id"], "workspace_id": team["workspace_id"],
                "invitation_id": invitation["id"], "account_id": self.accounts[1],
                "intent_fence": invitation["execution_fence"], "parent_task_id": item["task_id"],
                "manager_account_id": self.accounts[0], "manager_revision": team["manager_revision"],
                "request_key": "save-failure-context-test",
            })
            result = self.run_task("team_accept", accepted["run_id"])
        self.assertEqual("partial_success", result["status"])
        invitation = self.store.get_invitation(team["id"], item["invitation_id"])
        self.assertEqual("joined", invitation["membership_state"])
        self.assertFalse(invitation["local_saved"])
        self.assertTrue(self.store.get_account_states(team["id"], [self.accounts[1]])[self.accounts[1]]["already_member"])


    def test_sync_retry_key_replays_new_run_and_keeps_old_run(self):
        submitted = self.execution.enqueue_operation(None, "team_sync", {
            "team_id": self.bind()["id"], "request_key": "sync-before-manual-retry",
        })
        remote = _Remote(self.accounts)
        remote.fail_snapshot = True
        with patch.object(execution_common, "remote_adapter", return_value=remote):
            self.run_identity("team_sync", submitted)
        task = operations.get_task(submitted["task_id"])
        retry = self.execution.retry_task(task, request_key="sync-manual-retry-key-0001")
        replay = self.execution.retry_task(task, request_key="sync-manual-retry-key-0001")
        self.assertEqual(retry, replay)
        self.assertNotEqual(submitted["run_id"], retry["run_id"])
        self.assertEqual(2, len(operations.get_task(submitted["task_id"])["runs"]))
        remote.fail_snapshot = False
        with patch.object(execution_common, "remote_adapter", return_value=remote):
            self.assertEqual("success", self.run_identity("team_sync", retry)["status"])


    def test_pending_or_accepted_invitation_accepts_without_manager_auth_or_new_capacity(self):
        from cryptography.fernet import Fernet

        team = self.bind()
        request = self.store.create_join_request(
            team["id"], operation="continue", targets=[{"account_id": self.accounts[1]}],
            task_factory=self.execution.enqueue_operation,
        )
        self.run_task("team_join_request", request["run_id"])
        item = self.store.list_join_items(team["id"], request["id"])["items"][0]
        self.store.update_invitation(team["id"], item["invitation_id"], changes={
            "invitation_state": "accepted", "remote_invitation_id": "existing-invite",
        })
        remote = _Remote(self.accounts)
        remote.joined = True
        remote.fail_snapshot = True
        with patch.object(execution_common, "remote_adapter", return_value=remote), patch.dict(
            "os.environ", {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()}
        ):
            self.run_task("team_join", item["run_id"])
            self.ready(item["run_id"])
            self.run_task("team_join", item["run_id"])
            accept = self.child(item["task_id"], "team_accept")
            self.assertEqual("success", self.run_task("team_accept", accept["last_run_id"])["status"])
            self.ready(item["run_id"])
            self.assertEqual("success", self.run_task("team_join", item["run_id"])["status"])
        self.assertEqual([], remote.invite_accounts)


    def test_interrupted_identity_child_gets_new_run_before_remote_recovery(self):
        probe = self.store.create_probe(manager_account_id=self.accounts[0])
        submission = self.execution.enqueue_operation(None, "team_probe", {
            "probe_id": probe["id"], "manager_account_id": self.accounts[0],
            "request_key": "restart-identity-child-test",
        })
        self.run_task("team_probe", submission["run_id"])
        original = self.child(submission["task_id"], "team_probe")
        self.interrupt(original["last_run_id"])
        busy = task_gateway.submit_durable_operation(
            task_type="live_check", account_id=self.accounts[0], email="execution-0@example.test",
            source_system="synthetic_service", source_id="busy-recovery", dispatch=False,
        )
        self.ready(submission["run_id"])
        waiting = self.run_task("team_probe", submission["run_id"])
        self.assertEqual("deferred", waiting["status"])
        self.assertEqual("waiting_account", waiting["reason"])
        operations.request_run_cancel(busy["run_id"])
        self.ready(submission["run_id"])
        self.assertEqual("deferred", self.run_task("team_probe", submission["run_id"])["status"])
        newer = self.child(submission["task_id"], "team_probe")
        self.assertNotEqual(original["last_run_id"], newer["last_run_id"])
        with patch.object(execution_common, "remote_adapter", return_value=_Remote(self.accounts)):
            self.assertEqual("success", self.run_task("team_probe", newer["last_run_id"])["status"])
            self.ready(submission["run_id"])
            self.assertEqual("success", self.run_task("team_probe", submission["run_id"])["status"])


    def test_restart_recovers_interrupted_parent_and_preserves_business_ownership(self):
        team = self.bind()
        request = self.store.create_join_request(
            team["id"], targets=[{"account_id": self.accounts[1]}],
            task_factory=self.execution.enqueue_operation,
        )
        self.run_task("team_join_request", request["run_id"])
        item = self.store.list_join_items(team["id"], request["id"])["items"][0]
        self.interrupt(item["run_id"])
        self.execution.reconcile_execution_projections(recover=True)
        invitation = self.store.get_invitation(team["id"], item["invitation_id"])
        self.assertEqual("queued", invitation["execution_status"])
        self.assertNotEqual(item["run_id"], invitation["last_run_id"])
        observed_7_1 = execution_dbfacts1.facts_restart_recovers_interrupted_parent_and_preserves_business_ownership_7(self.accounts, team)
        self.assertEqual(team['id'], observed_7_1)


    def test_cancelled_parent_prevents_late_acceptance_and_drains_cancelled_outbox(self):
        from core.operations.runtime import OperationCancelled

        team = self.bind()
        request = self.store.create_join_request(
            team["id"], targets=[{"account_id": self.accounts[1]}],
            task_factory=self.execution.enqueue_operation,
        )
        self.execution.cancel_task(operations.get_task(request["task_id"]))
        with self.assertRaises(OperationCancelled):
            self.store.accept_join_item(team["id"], request["id"], 0,
                                        task_factory=self.execution.enqueue_operation)
        item = self.store.list_join_items(team["id"], request["id"])["items"][0]
        self.assertEqual("pending", item["acceptance_status"])
        observed_8_1 = execution_dbfacts1.facts_cancelled_parent_prevents_late_acceptance_and_drains_cancelled_outbox_8(self.accounts)
        self.assertEqual(0, observed_8_1)


    def test_restart_after_unknown_write_reconciles_snapshot_before_new_invite(self):
        team = self.bind()
        request = self.store.create_join_request(
            team["id"], targets=[{"account_id": self.accounts[1]}],
            task_factory=self.execution.enqueue_operation,
        )
        self.run_task("team_join_request", request["run_id"])
        item = self.store.list_join_items(team["id"], request["id"])["items"][0]
        self.run_task("team_join", item["run_id"])
        self.ready(item["run_id"])
        self.run_task("team_join", item["run_id"])
        original = self.child(item["task_id"], "team_invite")
        execution_dbfacts1.facts_restart_after_unknown_write_reconciles_snapshot_before_new_invite_9(original)
        self.ready(item["run_id"])
        self.assertEqual("deferred", self.run_task("team_join", item["run_id"])["status"])
        newer = self.child(item["task_id"], "team_invite")
        self.assertNotEqual(original["last_run_id"], newer["last_run_id"])
        remote = _Remote(self.accounts)
        remote.invited = True
        with patch.object(execution_common, "remote_adapter", return_value=remote):
            result = self.run_task("team_invite", newer["last_run_id"])
        self.assertEqual("success", result["status"], result)
        self.assertEqual([], remote.invite_accounts)
        self.assertEqual(2, len(operations.get_task(original["id"])["runs"]))


    def test_reverify_switching_manager_keeps_old_receipt_and_checks_current_identity(self):
        team = self.bind()
        probe = self.store.create_probe(manager_account_id=self.accounts[1])
        probe = self.store.update_probe(probe["id"], status="success", workspaces=[{
            "workspace_id": team["workspace_id"], "workspace_type": "team",
            "role": "admin", "can_manage": True,
        }])
        submission = self.execution.enqueue_operation(None, "team_reverify", {
            "team_id": team["id"], "request_key": "reverify-manager-switch-request",
        })
        self.run_task("team_reverify", submission["run_id"])
        old_child = self.child(submission["task_id"], "team_reverify")
        remote = _Remote(self.accounts)
        remote.on_discover = lambda: self.store.patch_team(
            team["id"], expected_revision=team["revision"], changes={"manager_account_id": self.accounts[1]},
            probe_id=probe["id"], probe_revision=probe["revision"],
        )
        with patch.object(execution_common, "remote_adapter", return_value=remote):
            old_result = self.run_task("team_reverify", old_child["last_run_id"])
            self.assertTrue(old_result["result_summary"]["manager_changed"])
            self.ready(submission["run_id"])
            self.run_task("team_reverify", submission["run_id"])
            current_child = self.child(submission["task_id"], "team_reverify")
            self.assertEqual(self.accounts[1], current_child["account_id"])
            self.assertEqual("success", self.run_task("team_reverify", current_child["last_run_id"])["status"])
            self.ready(submission["run_id"])
            self.assertEqual("success", self.run_task("team_reverify", submission["run_id"])["status"])
        observed_10_1 = execution_dbfacts1.facts_reverify_switching_manager_keeps_old_receipt_and_checks_current_identity_10(self.accounts, team)
        self.assertEqual(1, observed_10_1)


    def test_sync_batch_links_reused_tasks_without_reassigning_original_batch(self):
        team = self.bind()
        first, refs, reused, second = execution_dbfacts1.facts_sync_batch_links_reused_tasks_without_reassigning_original_batch_11(team)
        self.assertEqual(refs["task_id"], reused["task_id"])
        self.assertEqual(first["batch_id"], operations.get_task(refs["task_id"])["batch_id"])
        observed_12_1 = execution_dbfacts1.facts_sync_batch_links_reused_tasks_without_reassigning_original_batch_12(first, refs, second)
        self.assertEqual([(first['batch_id'],), (second['batch_id'],)], observed_12_1)
        operations.request_run_cancel(refs["run_id"])
        self.execution.reconcile_execution_projections()
        observed_13_1 = execution_dbfacts1.facts_sync_batch_links_reused_tasks_without_reassigning_original_batch_13(second)
        self.assertEqual('stopped', observed_13_1)
