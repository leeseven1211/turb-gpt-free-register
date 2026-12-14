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


class TeamExecutionTestsCases1:
    def test_enqueue_shares_callers_transaction_and_indexes_team_identity(self):
        team = self.bind()
        submitted = execution_dbfacts1.facts_enqueue_shares_callers_transaction_and_indexes_team_identity_1(self.accounts, team)
        task = operations.get_task(submitted["task_id"])
        self.assertEqual(team["id"], task["team_id"])
        self.assertEqual("team_sync", task["task_type"])
        self.assertIsNone(task["account_id"])
        self.assertEqual("openai_interactive", operations.get_run(submitted["run_id"])["resource_family"])
        with self.assertRaisesRegex(RuntimeError, "测试回滚"):
            execution_dbfacts1.facts_enqueue_shares_callers_transaction_and_indexes_team_identity_3(self.accounts, team)
        observed_2_1 = execution_dbfacts1.facts_enqueue_shares_callers_transaction_and_indexes_team_identity_2()
        self.assertEqual(1, observed_2_1)


    def test_binding_outbox_recovers_task_once_after_consumer_restart(self):
        team = self.bind()
        first = self.execution.process_pending_outbox()
        self.assertEqual(1, first)
        self.assertEqual(0, self.execution.process_pending_outbox())
        observed_4_1, observed_4_3 = execution_dbfacts1.facts_binding_outbox_recovers_task_once_after_consumer_restart_4(team)
        self.assertEqual(1, observed_4_1)
        self.assertEqual(team['id'], observed_4_3)


    def test_probe_discovery_persists_workspaces_without_binding_or_personal_session_write(self):
        probe = self.store.create_probe(manager_account_id=self.accounts[0])
        submission = self.execution.enqueue_operation(None, "team_probe", {
            "probe_id": probe["id"], "manager_account_id": self.accounts[0],
            "request_key": "execution-probe-request-0001",
        })
        remote = _Remote(self.accounts)
        with patch.object(execution_common, "remote_adapter", return_value=remote):
            result = self.run_identity("team_probe", submission)
        self.assertEqual("success", result["status"])
        saved = self.store.get_probe(probe["id"])
        self.assertEqual("success", saved["status"])
        self.assertEqual("workspace-execution", saved["workspaces"][0]["workspace_id"])
        self.assertEqual(0, self.store.list_teams()["total"])


    def test_sync_failure_retains_last_successful_member_and_seat_facts(self):
        team = self.bind()
        remote = _Remote(self.accounts)
        with patch.object(execution_common, "remote_adapter", return_value=remote):
            submission = self.execution.enqueue_operation(None, "team_sync", {
                "team_id": team["id"], "request_key": "execution-sync-success-0001",
            })
            self.assertEqual("success", self.run_identity("team_sync", submission)["status"])
            before = self.store.get_team(team["id"])
            remote.fail_snapshot = True
            submission = self.execution.enqueue_operation(None, "team_sync", {
                "team_id": team["id"], "request_key": "execution-sync-failed-0001",
            })
            self.assertEqual("failed", self.run_identity("team_sync", submission)["status"])
        after = self.store.get_team(team["id"])
        self.assertEqual(before["last_synced_at"], after["last_synced_at"])
        self.assertEqual(1, after["confirmed_member_count"])
        self.assertEqual(3, after["purchased_seats"])
        self.assertEqual("failed", after["last_sync_status"])


    def test_busy_manager_keeps_probe_request_durable_and_waits_for_exact_identity(self):
        busy = gateway_submit = task_gateway.submit_durable_operation(
            task_type="live_check", account_id=self.accounts[0], email="execution-0@example.test",
            source_system="synthetic_service", source_id="busy-manager", dispatch=False,
        )
        probe = self.store.create_probe(manager_account_id=self.accounts[0])
        submitted = self.execution.enqueue_operation(None, "team_probe", {
            "manager_account_id": self.accounts[0], "probe_id": probe["id"],
            "request_key": "busy-manager-probe-request",
        })
        result = self.run_task("team_probe", submitted["run_id"])
        self.assertEqual("deferred", result["status"])
        self.assertEqual("waiting_account", result["reason"])
        self.assertNotEqual(gateway_submit["task_id"], submitted["task_id"])
        operations.request_run_cancel(busy["run_id"])
        self.ready(submitted["run_id"])
        with patch.object(execution_common, "remote_adapter", return_value=_Remote(self.accounts)):
            self.assertEqual("success", self.run_identity("team_probe", submitted)["status"])


    def test_join_uses_separate_manager_and_member_tasks_and_persists_verified_context(self):
        from cryptography.fernet import Fernet
        from core.storage.runtime_config import decrypt_private_text

        team = self.bind()
        request = self.store.create_join_request(
            team["id"], targets=[{"account_id": self.accounts[1],
                                  "email_snapshot": "execution-1@example.test"}],
            task_factory=self.execution.enqueue_operation,
        )
        remote = _Remote(self.accounts)
        with patch.object(execution_common, "remote_adapter", return_value=remote), patch.dict(
            "os.environ", {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()}
        ):
            self.run_task("team_join_request", request["run_id"])
            item = self.store.list_join_items(team["id"], request["id"])["items"][0]
            self.assertEqual("accepted", item["acceptance_status"])
            # 第一次保存持久围栏，第二次发出母号子任务。
            self.ready(item["run_id"])
            self.run_task("team_join", item["run_id"])
            self.ready(item["run_id"])
            self.run_task("team_join", item["run_id"])
            invite = self.child(item["task_id"], "team_invite")
            self.assertEqual(self.accounts[0], invite["account_id"])
            self.assertEqual("queued", operations.get_run(item["run_id"])["status"])
            invite_result = self.run_task("team_invite", invite["last_run_id"])
            self.assertEqual("success", invite_result["status"], invite_result)
            # 邀请成功不能提前把加入父任务收成成功。
            self.assertEqual("queued", operations.get_run(item["run_id"])["status"])
            self.ready(item["run_id"])
            self.run_task("team_join", item["run_id"])
            accept = self.child(item["task_id"], "team_accept")
            self.assertEqual(self.accounts[1], accept["account_id"])
            self.assertNotEqual(invite["id"], accept["id"])
            self.assertEqual("success", self.run_task("team_accept", accept["last_run_id"])["status"])
            self.ready(item["run_id"])
            self.assertEqual("success", self.run_task("team_join", item["run_id"])["status"])
            invitation = self.store.get_invitation(team["id"], item["invitation_id"])
            self.assertEqual("joined", invitation["membership_state"])
            self.assertTrue(invitation["local_saved"])
            self.assertTrue(self.store.get_account_states(team["id"], [self.accounts[1]])[self.accounts[1]]["already_member"])
            saved = self.store.get_auth_context(team["id"], self.accounts[1])
            self.assertEqual("workspace-execution", saved["workspace_id"])
            self.assertIn('"workspace_id": "workspace-execution"', decrypt_private_text(saved["encrypted_context"]))
        self.assertEqual([self.accounts[0]], remote.invite_accounts)
        self.assertEqual([self.accounts[1]], remote.accept_accounts)


    def test_external_join_only_invites_and_succeeds_without_member_auth_or_accept_task(self):
        team = self.bind()
        invitation = self.store.prepare_external_invitation(team["id"], "friend@example.test")
        request = self.store.create_join_request(
            team["id"], targets=[{"account_id": None, "email_snapshot": invitation["email_snapshot"],
                                  "input_invitation_id": invitation["id"]}],
            task_factory=self.execution.enqueue_operation,
        )
        remote = _Remote(self.accounts)
        with patch.object(execution_common, "remote_adapter", return_value=remote):
            self.run_task("team_join_request", request["run_id"])
            item = self.store.list_join_items(team["id"], request["id"])["items"][0]
            self.assertEqual("accepted", item["acceptance_status"])
            self.assertTrue(operations.get_run(item["run_id"])["data"]["invite_only"])
            self.ready(item["run_id"])
            self.run_task("team_join", item["run_id"])
            self.ready(item["run_id"])
            self.run_task("team_join", item["run_id"])
            invite = self.child(item["task_id"], "team_invite")
            self.assertTrue(operations.get_run(invite["last_run_id"])["data"]["invite_only"])
            self.assertEqual("success", self.run_task("team_invite", invite["last_run_id"])["status"])
            self.ready(item["run_id"])
            result = self.run_task("team_join", item["run_id"])
            self.assertEqual("success", result["status"], result)
        saved = self.store.get_invitation(team["id"], invitation["id"])
        self.assertEqual("pending", saved["invitation_state"])
        self.assertEqual("unconfirmed", saved["membership_state"])
        self.assertFalse(saved["local_saved"])
        self.assertEqual("success", saved["execution_status"])
        self.assertEqual([self.accounts[0]], remote.invite_accounts)
        self.assertEqual([], remote.accept_accounts)
        observed_5_1, observed_5_3 = execution_dbfacts1.facts_external_join_only_invites_and_succeeds_without_member_auth_or_accept_task_5()
        self.assertEqual(0, observed_5_1)
        self.assertEqual(0, observed_5_3)


    def test_departed_external_member_with_accepted_history_is_invited_again(self):
        team = self.bind()
        invitation = self.store.prepare_external_invitation(team["id"], "friend@example.test")
        self.store.update_invitation(team["id"], invitation["id"], changes={
            "invitation_state": "accepted", "membership_state": "left",
            "local_saved": True, "active": False,
        })
        request = self.store.create_join_request(
            team["id"], targets=[{"account_id": None, "email_snapshot": invitation["email_snapshot"],
                                  "input_invitation_id": invitation["id"]}],
            task_factory=self.execution.enqueue_operation,
        )
        self.run_task("team_join_request", request["run_id"])
        item = self.store.list_join_items(team["id"], request["id"])["items"][0]
        self.ready(item["run_id"])
        self.run_task("team_join", item["run_id"])
        self.ready(item["run_id"])
        self.assertEqual("deferred", self.run_task("team_join", item["run_id"])["status"])
        invite = self.child(item["task_id"], "team_invite")
        remote = _Remote(self.accounts)
        with patch.object(execution_common, "remote_adapter", return_value=remote):
            self.assertEqual("success", self.run_task("team_invite", invite["last_run_id"])["status"])
            self.ready(item["run_id"])
            self.assertEqual("success", self.run_task("team_join", item["run_id"])["status"])
        saved = self.store.get_invitation(team["id"], invitation["id"])
        self.assertEqual("pending", saved["invitation_state"])
        self.assertEqual([self.accounts[0]], remote.invite_accounts)
        self.assertEqual([], remote.accept_accounts)


    def test_capacity_wait_and_cancel_keep_business_ownership_and_reservation(self):
        team = self.bind()
        self.store.apply_sync_snapshot(
            team["id"], workspace_id=team["workspace_id"], manager_account_id=self.accounts[0],
            manager_revision=team["manager_revision"], members=[], invitations=[],
            purchased_seats=0, members_complete=True, invitations_complete=True,
        )
        request = self.store.create_join_request(
            team["id"], targets=[{"account_id": self.accounts[1]}],
            task_factory=self.execution.enqueue_operation,
        )
        self.run_task("team_join_request", request["run_id"])
        item = self.store.list_join_items(team["id"], request["id"])["items"][0]
        self.ready(item["run_id"])
        self.run_task("team_join", item["run_id"])
        self.ready(item["run_id"])
        self.run_task("team_join", item["run_id"])
        invitation = self.store.get_invitation(team["id"], item["invitation_id"])
        self.assertEqual("accepted", item["acceptance_status"])
        self.assertFalse(invitation["seat_reserved"])
        self.execution.cancel_task(operations.get_task(item["task_id"]))
        observed_6_1 = execution_dbfacts1.facts_capacity_wait_and_cancel_keep_business_ownership_and_reservation_6(self.accounts, team)
        self.assertEqual(team['id'], observed_6_1)
