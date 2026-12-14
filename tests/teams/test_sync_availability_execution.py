"""工作区状态随同步写回，母号失败后仍保留成员核验证据。"""
from unittest.mock import patch

from flask import Flask

from core.teams import execution_common, submission
from core.teams import service
from core.storage import records
from core.teams.remote import TeamRemoteError
from tests.support_pg import PostgresTestCase
from tests.teams import test_execution as execution_support
from tests.teams.test_http_routes import _assert_response_contract
from webui.routes.teams import create_teams_blueprint
from tests.storage_support import other_records


class TeamSyncAvailabilityExecutionTests(PostgresTestCase):
    setUp = execution_support.TeamExecutionTests.setUp
    tearDown = execution_support.TeamExecutionTests.tearDown
    bind = execution_support.TeamExecutionTests.bind
    run_task = execution_support.TeamExecutionTests.run_task
    run_identity = execution_support.TeamExecutionTests.run_identity
    ready = execution_support.TeamExecutionTests.ready
    child = execution_support.TeamExecutionTests.child

    def synchronize(self, team, remote, key):
        receipt = self.execution.enqueue_operation(None, "team_sync", {
            "team_id": team["id"], "request_key": key,
        })
        with patch.object(execution_common, "remote_adapter", return_value=remote):
            result = self.run_identity("team_sync", receipt)
        return receipt, result

    def test_failed_manager_records_deactivated_member_evidence_and_preserves_snapshot(self):
        team = self.bind()
        self.store.apply_sync_snapshot(
            team["id"], workspace_id=team["workspace_id"],
            manager_account_id=self.accounts[0], manager_revision=1,
            members=[
                {"remote_user_id": "owner", "email": "execution-0@example.test", "role": "owner"},
                {"remote_user_id": "member", "email": "execution-1@example.test", "role": "member"},
            ], invitations=[], members_complete=True, invitations_complete=True,
        )
        before = self.store.get_team(team["id"])
        remote = _UnavailableRemote(self.accounts)
        receipt, result = self.synchronize(team, remote, "availability-failed-manager-0001")
        self.assertEqual(result["status"], "failed")
        after = self.store.get_team(team["id"])
        self.assertEqual(before["last_synced_at"], after["last_synced_at"])
        self.assertEqual(after["confirmed_member_count"], 2)
        self.assertEqual(remote.checked_accounts, [self.accounts[1]])
        data = service.get_team(team["id"])["team"]
        self.assertEqual(data["availability"]["status"], "deactivated")
        self.assertEqual(data["availability"]["checked_by_account_id"], str(self.accounts[1]))
        self.assertEqual(data["last_sync_error"]["code"], "account_deactivated")
        self.assertEqual(data["latest_sync_task"]["task_id"], str(receipt["task_id"]))
        self.assertEqual(data["latest_sync_task"]["run_id"], str(receipt["run_id"]))
        self.assertEqual(data["latest_sync_task"]["status"], "failed")
        app = Flask(__name__)
        app.register_blueprint(create_teams_blueprint(None))
        client = app.test_client()
        response = client.get(f"/api/teams/{team['id']}")
        self.assertEqual(response.status_code, 200)
        _assert_response_contract(response, "get", f"/api/teams/{team['id']}")
        self.assertEqual(response.json["data"]["team"]["availability"]["status"], "deactivated")

    def test_successful_sync_replaces_old_status_and_clears_error(self):
        team = self.bind()
        self.store.update_team_observation(
            team["id"], availability={
                "status": "deactivated", "reason_code": "team_workspace_deactivated",
            }, last_sync_error={
                "code": "team_auth_required", "message": "认证失效",
                "stage": "manager_verify", "retryable": True,
            }, manager_revision=1,
        )
        receipt, result = self.synchronize(
            team, _AvailableRemote(self.accounts), "availability-success-clear-0001",
        )
        self.assertEqual(result["status"], "success")
        data = service.get_team(team["id"])["team"]
        self.assertEqual(data["availability"]["status"], "available")
        self.assertIsNone(data["last_sync_error"])
        self.assertEqual(data["latest_sync_task"]["task_id"], str(receipt["task_id"]))
        self.assertEqual(data["latest_sync_task"]["status"], "success")

    def test_pending_role_batch_remains_visible_to_polling_after_page_reload(self):
        team = self.bind()
        receipt = self.execution.enqueue_operation(None, "team_member_roles", {
            "team_id": team["id"], "request_key": "availability-role-polling-0001",
            "role": "owner", "members": [], "requested_count": 0,
        })
        saved = self.store.get_team(team["id"])
        self.assertEqual(saved["processing_count"], 1)
        listing = self.store.list_teams()["items"]
        self.assertEqual(listing[0]["processing_count"], 1)
        self.execution.cancel_task({"id": receipt["task_id"]})
        self.assertEqual(self.store.get_team(team["id"])["processing_count"], 0)

    def test_locally_deactivated_manager_still_checks_workspace_through_members(self):
        team = self.bind()
        self.store.apply_sync_snapshot(
            team["id"], workspace_id=team["workspace_id"],
            manager_account_id=self.accounts[0], manager_revision=1,
            members=[{
                "remote_user_id": "member", "email": "execution-1@example.test", "role": "member",
            }], invitations=[], members_complete=True, invitations_complete=True,
        )
        other_records.update_account( self.accounts[0], {"account_status": "deactivated"})
        receipt = service.sync_team(team["id"], {}, "availability-local-manager-dead-0001")
        remote = _UnavailableRemote(self.accounts)
        with patch.object(execution_common, "remote_adapter", return_value=remote):
            result = self.run_task("team_sync", receipt["run_id"])
        self.assertEqual(result["status"], "failed")
        team = service.get_team(team["id"])["team"]
        self.assertEqual(team["last_sync_status"], "failed")
        self.assertEqual(team["availability"]["status"], "deactivated")
        self.assertEqual(team["last_sync_error"]["code"], "account_deactivated")
        self.assertEqual(remote.checked_accounts, [self.accounts[1]])

    def test_permission_reverification_preserves_sync_observations(self):
        team = self.bind()
        self.store.update_team_observation(
            team["id"], availability={"status": "deactivated"},
            last_sync_error={
                "code": "team_auth_required", "message": "管理认证失效",
                "stage": "manager_verify", "retryable": True,
            }, manager_revision=1,
        )
        receipt = self.execution.enqueue_operation(None, "team_reverify", {
            "team_id": team["id"], "request_key": "availability-reverify-preserve-0001",
        })
        with patch.object(execution_common, "remote_adapter", return_value=_AvailableRemote(self.accounts)):
            self.assertEqual(self.run_identity("team_reverify", receipt)["status"], "success")
        saved = self.store.get_team(team["id"])
        self.assertEqual(saved["permissions"]["availability"]["status"], "deactivated")
        self.assertEqual(saved["permissions"]["last_sync_error"]["code"], "team_auth_required")

    def test_manager_deactivated_after_child_enqueue_still_saves_member_evidence(self):
        team = self.bind()
        self.store.apply_sync_snapshot(
            team["id"], workspace_id=team["workspace_id"],
            manager_account_id=self.accounts[0], manager_revision=1,
            members=[{
                "remote_user_id": "member", "email": "execution-1@example.test", "role": "member",
            }], invitations=[], members_complete=True, invitations_complete=True,
        )
        receipt = service.sync_team(team["id"], {}, "availability-manager-admission-race-0001")
        self.run_task("team_sync", receipt["run_id"])
        child = self.child(receipt["task_id"], "team_sync")
        other_records.update_account( self.accounts[0], {"account_status": "deactivated"})
        self.assertEqual(self.run_task("team_sync", child["last_run_id"])["status"], "deactivated")
        self.ready(receipt["run_id"])
        remote = _UnavailableRemote(self.accounts)
        with patch.object(execution_common, "remote_adapter", return_value=remote):
            self.run_task("team_sync", receipt["run_id"])
        team = service.get_team(team["id"])["team"]
        self.assertEqual(team["last_sync_status"], "failed")
        self.assertEqual(team["availability"]["status"], "deactivated")
        self.assertEqual(remote.checked_accounts, [self.accounts[1]])

    def test_old_deactivated_child_does_not_mark_new_manager_unavailable(self):
        team = self.bind()
        receipt = service.sync_team(team["id"], {}, "availability-changed-manager-race-0001")
        self.run_task("team_sync", receipt["run_id"])
        old_child = self.child(receipt["task_id"], "team_sync")
        other_records.update_account( self.accounts[0], {"account_status": "deactivated"})
        with self.store.transaction() as conn:
            conn.execute(
                f"UPDATE {self.store.table('team_workspaces')} "
                "SET manager_account_id=%s,manager_revision=2 WHERE id=%s",
                (self.accounts[2], team["id"]),
            )
        self.assertEqual(self.run_task("team_sync", old_child["last_run_id"])["status"], "deactivated")
        self.ready(receipt["run_id"])
        result = self.run_task("team_sync", receipt["run_id"])
        self.assertEqual(result["status"], "deferred")
        new_child = self.child(receipt["task_id"], "team_sync")
        self.assertNotEqual(old_child["id"], new_child["id"])
        self.assertEqual(new_child["account_id"], self.accounts[2])
        self.assertIsNone(service.get_team(team["id"])["team"]["last_sync_error"])

    def test_manager_changed_during_admission_retries_current_identity(self):
        team = self.bind()
        receipt = service.sync_team(team["id"], {}, "availability-admission-manager-change-0001")
        original = self.execution.enqueue_operation

        def changed_during_enqueue(conn, kind, payload):
            if payload.get("identity_child"):
                with self.store.transaction() as db:
                    db.execute(
                        f"UPDATE {self.store.table('team_workspaces')} "
                        "SET manager_account_id=%s,manager_revision=2 WHERE id=%s",
                        (self.accounts[2], team["id"]),
                    )
                raise TeamRemoteError("account_deactivated", "原管理账号已停用")
            return original(conn, kind, payload)

        with patch.object(submission, "enqueue_operation", side_effect=changed_during_enqueue):
            result = self.run_task("team_sync", receipt["run_id"])
        self.assertEqual(result["status"], "deferred")
        data = service.get_team(team["id"])["team"]
        self.assertEqual(data["manager_account"]["id"], str(self.accounts[2]))
        self.assertIsNone(data["last_sync_error"])
        self.ready(receipt["run_id"])
        self.run_task("team_sync", receipt["run_id"])
        child = self.child(receipt["task_id"], "team_sync")
        self.assertEqual(child["account_id"], self.accounts[2])


class _UnavailableRemote(execution_support._Remote):
    def __init__(self, accounts):
        super().__init__(accounts)
        self.checked_accounts = []

    def snapshot(self, manager_account_id, workspace_id):
        raise TeamRemoteError("account_deactivated", "管理账号已停用", retryable=False)

    def workspace_status(self, account_id, workspace_id, *, reuse_only=False):
        assert reuse_only, "成员核验应只复用既有认证"
        self.checked_accounts.append(account_id)
        return {
            "status": "deactivated", "reason_code": "team_workspace_deactivated",
            "message": "远端已确认工作区停用",
        }


class _AvailableRemote(execution_support._Remote):
    def snapshot(self, manager_account_id, workspace_id):
        result = super().snapshot(manager_account_id, workspace_id)
        result["workspace"].update({
            "workspace_id": workspace_id, "is_deactivated": False,
            "can_access_with_session": True,
        })
        return result
