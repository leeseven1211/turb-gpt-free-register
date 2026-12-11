"""Team 成员角色调整的持久受理、逐项执行与恢复回归。"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import patch

from flask import Flask
import pytest

from core.teams import execution_common
from core.operations import task_gateway
from core.storage import postgres
from core.storage.operations import store as operations
from core.teams import service
from core.teams.errors import TeamError
from core.teams.validation import validate_payload
from tests.support_pg import PostgresTestCase
from tests.teams import test_execution as execution_fixture


@pytest.mark.parametrize("role", ["owner", "admin", "member"])
def test_member_role_payload_preserves_decimal_ids_and_requires_known_role(role):
    payload = {"member_ids": ["9007199254740993", "2", "2"], "role": role}
    assert validate_payload("member_roles", payload) == payload


@pytest.mark.parametrize(("payload", "field"), [
    ({"member_ids": [], "role": "owner"}, "member_ids"),
    ({"member_ids": [2], "role": "admin"}, "member_ids"),
    ({"member_ids": ["2"]}, "role"),
    ({"role": "member"}, "member_ids"),
    ({"member_ids": ["2"], "role": "unknown"}, "role"),
    ({"member_ids": ["2"], "role": True}, "role"),
])
def test_member_role_payload_rejects_invalid_targets_and_roles(payload, field):
    with pytest.raises(TeamError) as caught:
        validate_payload("member_roles", payload)
    assert caught.value.code == "parameter_invalid"
    assert caught.value.field == field


def test_member_role_payload_accepts_500_members_and_rejects_one_more():
    assert len(validate_payload("member_roles", {"member_ids": ["1"] * 500, "role": "admin"})["member_ids"]) == 500
    with pytest.raises(TeamError) as caught:
        validate_payload("member_roles", {"member_ids": ["1"] * 501, "role": "admin"})
    assert caught.value.field == "member_ids"


def test_member_role_http_returns_action_receipt_and_forwards_idempotency(monkeypatch):
    from webui.routes import teams

    calls = []
    receipt = {"accepted": True, "reused": False, "team_id": "9007199254740993",
               "task_id": "9007199254740995", "run_id": "9007199254740997", "status": "queued"}

    def submit(team_id, payload, key):
        calls.append((team_id, payload, key))
        return receipt

    monkeypatch.setattr(teams, "service", SimpleNamespace(change_member_roles=submit))
    app = Flask(__name__)
    app.register_blueprint(teams.create_teams_blueprint(None))
    response = app.test_client().post(
        "/api/teams/9007199254740993/members/roles",
        json={"member_ids": ["9007199254740999"], "role": "admin"},
        headers={"Idempotency-Key": "member-role-http-key-0001"},
    )
    assert response.status_code == 202
    assert response.get_json()["data"] == receipt
    assert calls == [("9007199254740993", {"member_ids": ["9007199254740999"], "role": "admin"},
                      "member-role-http-key-0001")]


class TeamMemberRoleTests(PostgresTestCase):
    setUp = execution_fixture.TeamExecutionTests.setUp
    tearDown = execution_fixture.TeamExecutionTests.tearDown
    bind = execution_fixture.TeamExecutionTests.bind
    run_task = execution_fixture.TeamExecutionTests.run_task
    ready = execution_fixture.TeamExecutionTests.ready
    child = execution_fixture.TeamExecutionTests.child
    interrupt = execution_fixture.TeamExecutionTests.interrupt

    def team_members(self):
        team = self.bind()
        members = [
            {"remote_user_id": "owner", "email": "execution-0@example.test",
             "account_id": self.accounts[0], "role": "owner"},
            {"remote_user_id": "external-one", "email": "friend-one@example.test", "role": "member"},
            {"remote_user_id": "external-two", "email": "friend-two@example.test", "role": "member"},
        ]
        self.store.apply_sync_snapshot(
            team["id"], workspace_id=team["workspace_id"], manager_account_id=self.accounts[0],
            manager_revision=team["manager_revision"], members=members, invitations=[],
            members_complete=True, invitations_complete=True,
        )
        rows = self.store.list_members(team["id"])["items"]
        return self.store.get_team(team["id"]), {row["remote_user_id"]: row for row in rows}

    def submit(self, team, members, *, role="admin", key="member-role-submit-key-0001"):
        with patch.object(task_gateway, "notify_dispatch"):
            return service.change_member_roles(
                str(team["id"]), {"member_ids": [str(row["id"]) for row in members], "role": role}, key,
            )

    def drive(self, submission, remote, *, limit=30):
        with patch.object(execution_common, "remote_adapter", return_value=remote):
            for _ in range(limit):
                self.ready(submission["run_id"])
                result = self.run_task("team_member_roles", submission["run_id"])
                if result["status"] != "deferred":
                    return result
                parent = operations.get_run(int(submission["run_id"]))
                child_id = parent["data"].get("role_child_run_id")
                child = operations.get_run(int(child_id)) if child_id else None
                if child and child["status"] == "queued":
                    self.ready(child["id"])
                    self.run_task("team_member_roles", child["id"])
        self.fail("角色父任务未在预期轮次内收口")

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
        with self.store.transaction() as conn:
            for index in range(121):
                operations.create_runtime_task(
                    task_type="team_member_roles", account_id=None, email="",
                    source_system="team_management", source_id=f"role-progress-child-{index}",
                    team_id=41, parent_task_id=parent["id"], conn=conn,
                    data={"team_id": 41, "workspace_id": "progress-workspace", "manager_account_id": 1,
                          "manager_revision": 1, "role": "admin", "identity_child": True,
                          "coordinator_run_id": parent["run"]["id"],
                          "member": {"member_id": index + 1, "remote_user_id": f"progress-member-{index}"}},
                )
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
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {postgres.qualified('team_workspaces')} "
                        "SET manager_revision=manager_revision+1 WHERE id=%s", (team["id"],))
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
            with postgres.connect() as conn, conn.cursor() as cur:
                cur.execute(f"UPDATE {postgres.qualified('team_workspaces')} "
                            "SET manager_revision=manager_revision+1 WHERE id=%s", (team["id"],))

        remote.after_remote = change_manager
        result = self.drive(submission, remote)
        self.assertEqual("failed", result["status"], result)
        self.assertEqual("member", self.store.get_member(team["id"], members["external-one"]["id"])["role"])
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT count(*) FROM {postgres.qualified('team_execution_receipts')} "
                        "WHERE team_id=%s AND kind='member_role'", (team["id"],))
            self.assertEqual(1, cur.fetchone()[0])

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

    def test_cancelled_parent_cannot_create_following_role_child(self):
        team, members = self.team_members()
        submission = self.submit(team, [members["external-one"], members["external-two"]])
        self.execution.cancel_task(operations.get_task(int(submission["task_id"])))
        self.assertEqual("cancelled", operations.get_run(int(submission["run_id"]))["status"])
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT count(*) FROM {postgres.qualified('operation_tasks')} "
                        "WHERE parent_task_id=%s", (int(submission["task_id"]),))
            self.assertEqual(0, cur.fetchone()[0])


class _RoleRemote:
    """仅替换业务远端，受理、Run、互斥与写回走真实实现。"""

    def __init__(self, members):
        self.members = deepcopy(members)
        self.calls = []
        self.unknown = set()
        self.rejected = set()
        self.after_remote = None

    def change_member_role(self, manager_account_id, workspace_id, remote_user_id, role):
        from core.teams.remote import TeamRemoteError

        self.calls.append(remote_user_id)
        if remote_user_id in self.unknown:
            raise TeamRemoteError("team_role_change_unconfirmed", "远端角色尚未确认", retryable=True)
        if remote_user_id in self.rejected:
            raise TeamRemoteError("team_role_change_too_early", "远端限制三十天内转移角色", retryable=True)
        self.members[remote_user_id]["role"] = role
        if self.after_remote:
            callback, self.after_remote = self.after_remote, None
            callback()
        return {"remote_user_id": remote_user_id, "role": role, "verified": True,
                "checked_at": datetime.now(timezone.utc).isoformat()}
