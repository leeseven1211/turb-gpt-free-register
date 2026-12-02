"""成员自行退出的账号身份、逐项执行和本地释放回归。"""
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
from core.storage import postgres, records
from core.storage.operations import store as operations
from core.teams import service
from core.teams.errors import TeamError
from core.teams.validation import validate_payload
from tests.support_pg import PostgresTestCase
from tests.teams import test_execution as execution_fixture


def test_leave_payload_keeps_decimal_ids_and_allows_500():
    payload = {"member_ids": ["9007199254740993", "2", "2"]}
    assert validate_payload("member_leave", payload) == payload
    assert len(validate_payload("member_leave", {"member_ids": ["1"] * 500})["member_ids"]) == 500


@pytest.mark.parametrize("payload", [{}, {"member_ids": []}, {"member_ids": [1]}, {"member_ids": ["1"] * 501}])
def test_leave_payload_rejects_missing_or_invalid_member_ids(payload):
    with pytest.raises(TeamError) as caught:
        validate_payload("member_leave", payload)
    assert caught.value.field == "member_ids"


def test_leave_http_preserves_ids_and_returns_durable_receipt(monkeypatch):
    from webui.routes import teams

    calls = []
    receipt = {"accepted": True, "reused": False, "team_id": "9007199254740993",
               "task_id": "9007199254740995", "run_id": "9007199254740997", "status": "queued"}

    def leave(team_id, payload, key):
        calls.append((team_id, payload, key))
        return receipt

    monkeypatch.setattr(teams, "service", SimpleNamespace(leave_members=leave))
    app = Flask(__name__)
    app.register_blueprint(teams.create_teams_blueprint(None))
    response = app.test_client().post(
        "/api/teams/9007199254740993/members/leave", json={"member_ids": ["9007199254740999"]},
        headers={"Idempotency-Key": "member-leave-http-request-0001"},
    )
    assert response.status_code == 202
    assert response.get_json()["data"] == receipt
    assert calls == [("9007199254740993", {"member_ids": ["9007199254740999"]}, "member-leave-http-request-0001")]


class TeamMemberLeaveTests(PostgresTestCase):
    setUp = execution_fixture.TeamExecutionTests.setUp
    tearDown = execution_fixture.TeamExecutionTests.tearDown
    bind = execution_fixture.TeamExecutionTests.bind
    run_task = execution_fixture.TeamExecutionTests.run_task
    ready = execution_fixture.TeamExecutionTests.ready
    child = execution_fixture.TeamExecutionTests.child
    interrupt = execution_fixture.TeamExecutionTests.interrupt

    def team_members(self):
        team = self.bind()
        remote = [
            {"remote_user_id": f"user-{index}", "account_id": account,
             "email": f"execution-{index}@example.test", "role": "owner" if index == 0 else "member"}
            for index, account in enumerate(self.accounts[:3])
        ]
        remote.append({"remote_user_id": "external", "email": "external@example.test", "role": "member"})
        self.store.apply_sync_snapshot(
            team["id"], workspace_id=team["workspace_id"], manager_account_id=self.accounts[0],
            manager_revision=team["manager_revision"], members=remote, invitations=[],
            members_complete=True, invitations_complete=True,
        )
        members = {item["remote_user_id"]: item for item in self.store.list_members(team["id"])["items"]}
        return self.store.get_team(team["id"]), members

    def submit(self, team, members, *, key="member-leave-submit-request-0001"):
        with patch.object(task_gateway, "notify_dispatch"):
            return service.leave_members(str(team["id"]), {
                "member_ids": [str(item["id"]) for item in members],
            }, key)

    def drive(self, submission, remote, *, limit=30):
        with patch.object(self.execution, "remote_adapter", return_value=remote):
            for _ in range(limit):
                self.ready(int(submission["run_id"]))
                result = self.run_task("team_member_leave", int(submission["run_id"]))
                if result["status"] != "deferred":
                    return result
                parent = operations.get_run(int(submission["run_id"]))
                child_id = parent["data"].get("leave_child_run_id")
                child = operations.get_run(int(child_id)) if child_id else None
                if child and child["status"] == "queued":
                    self.ready(child["id"])
                    self.run_task("team_member_leave", child["id"])
        self.fail("成员退出任务未在预期轮次收口")

    def test_member_uses_own_account_when_manager_is_deactivated_and_releases_ownership(self):
        team, members = self.team_members()
        records.patch_row(records.ACCOUNTS, self.accounts[0], {"account_status": "deactivated"})
        submission = self.submit(team, [members["user-1"]])
        replay = self.submit(team, [members["user-1"]])
        self.assertEqual(submission, replay)
        remote = _LeaveRemote()
        result = self.drive(submission, remote)
        self.assertEqual("success", result["status"], result)
        self.assertEqual([self.accounts[1]], remote.calls)
        self.assertEqual("left", self.store.get_member(team["id"], members["user-1"]["id"])["membership_state"])
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT count(*) FROM {postgres.qualified('team_account_ownership')} WHERE account_id=%s",
                        (self.accounts[1],))
            self.assertEqual(0, cur.fetchone()[0])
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
        records.patch_row(records.ACCOUNTS, self.accounts[1], {"account_status": "deactivated"})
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
        records.patch_row(records.ACCOUNTS, self.accounts[1], {"account_status": "deactivated"})
        remote = _LeaveRemote()
        result = self.drive(submission, remote)
        self.assertEqual("partial_success", result["status"], result)
        self.assertEqual([self.accounts[2]], remote.calls)
        progress = operations.get_run_progress(int(submission["task_id"]), int(submission["run_id"]))
        self.assertEqual(["failed", "success"], [item["status"] for item in progress["outcome"]["child_tasks"]])

    def test_other_manager_revision_change_does_not_block_member_self_leave(self):
        team, members = self.team_members()
        submission = self.submit(team, [members["user-1"]])
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {postgres.qualified('team_workspaces')} "
                        "SET manager_revision=manager_revision+1,manager_account_id=%s WHERE id=%s",
                        (self.accounts[3], team["id"]))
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
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(f"INSERT INTO {postgres.qualified('team_invitations')} "
                        "(team_id,target_key,account_id,email_snapshot,invitation_state,execution_status,active) "
                        "VALUES (%s,%s,%s,%s,'pending','success',FALSE)",
                        (team["id"], f"account:{self.accounts[1]}", self.accounts[1], "execution-1@example.test"))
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
        with patch.object(self.execution, "remote_adapter", return_value=remote), patch.object(
            self.store, "apply_member_leave_receipt",
            side_effect=TeamError("team_store_unavailable", "测试写回暂不可用", retryable=True),
        ):
            self.run_task("team_member_leave", child["last_run_id"])
        self.interrupt(child["last_run_id"])
        records.patch_row(records.ACCOUNTS, self.accounts[1], {"account_status": "deactivated"})
        result = self.drive(submission, remote)
        self.assertEqual("success", result["status"], result)
        self.assertEqual(2, len(result["result_summary"]["item_pages"]["0"]))
        self.assertEqual([self.accounts[1], self.accounts[2]], remote.calls)

    def before_leave_control_fixture(self, signal):
        """保留真实 Team 前置读取，只替换账号执行上下文和远端发送边界。"""
        team, members = self.team_members()
        fixed = {"member_id": members["user-1"]["id"], "account_id": self.accounts[1],
                 "remote_user_id": "user-1"}
        data = {"team_id": team["id"], "workspace_id": team["workspace_id"],
                "manager_account_id": team["manager_account_id"],
                "manager_revision": team["manager_revision"], "member": fixed}
        delete_calls, receipts, intent_attempts = [], [], []

        def record_intent(action, **_kwargs):
            intent_attempts.append(action)
            raise signal

        def leave_workspace(account_id, workspace_id, remote_user_id=None, *,
                            on_authenticated=None, before_leave=None):
            on_authenticated()
            before_leave()
            delete_calls.append((account_id, workspace_id, remote_user_id))
            self.fail("控制信号后不应进入 DELETE 发送边界")

        context = SimpleNamespace(
            account_id=self.accounts[1], task_id=101, run_id=103,
            lease=lambda **_kwargs: nullcontext(), checkpoint=lambda: None,
            report=lambda **_kwargs: None, remote_request_started=record_intent,
            remote_request_receipt=lambda **receipt: receipts.append(receipt),
        )
        return context, data, SimpleNamespace(leave_workspace=leave_workspace), delete_calls, receipts, intent_attempts

    def test_before_leave_account_deactivation_propagates_without_delete_or_unknown_receipt(self):
        from core.teams import member_leaves

        signal = OperationAccountDeactivated("退出认证期间账号已由其他执行确认停用")
        context, data, remote, delete_calls, receipts, intent_attempts = self.before_leave_control_fixture(signal)
        with patch.object(self.execution, "remote_adapter", return_value=remote):
            with self.assertRaises(OperationAccountDeactivated) as caught:
                member_leaves._execute_member(context, data)
        self.assertIs(signal, caught.exception)
        self.assertEqual(["team_member_leave"], intent_attempts)
        self.assertEqual([], delete_calls)
        self.assertEqual([], receipts)

    def test_before_leave_auth_cancellation_becomes_runtime_cancel_without_delete_or_unknown_receipt(self):
        from core.teams import member_leaves

        signal = CancellationRequested("认证安全检查点收到退出任务取消请求")
        context, data, remote, delete_calls, receipts, intent_attempts = self.before_leave_control_fixture(signal)
        with patch.object(self.execution, "remote_adapter", return_value=remote):
            with self.assertRaises(OperationCancelled) as caught:
                member_leaves._execute_member(context, data)
        self.assertEqual(str(signal), str(caught.exception))
        self.assertEqual(["team_member_leave"], intent_attempts)
        self.assertEqual([], delete_calls)
        self.assertEqual([], receipts)

    def test_confirmed_leave_keeps_remote_fact_when_receipt_save_is_interrupted(self):
        from core.teams import member_leaves

        context, data, _, _, _, _ = self.before_leave_control_fixture(None)
        context.remote_request_started = lambda *_args, **_kwargs: None
        for signal in (
            OperationAccountDeactivated("退出已确认后账号被停用"),
            OperationCancelled("退出已确认后任务收到取消"),
            CancellationRequested("退出已确认后认证收到取消"),
        ):
            with self.subTest(signal=type(signal).__name__):
                remote = _LeaveRemote()
                with patch.object(self.execution, "remote_adapter", return_value=remote), patch.object(
                    member_leaves, "_save_receipt", side_effect=signal,
                ):
                    result = member_leaves._execute_member(context, data)
                self.assertEqual("request_unknown", result.status)
                self.assertTrue(result.summary["remote_left"])
                self.assertFalse(result.summary["local_binding_released"])
                self.assertEqual([self.accounts[1]], remote.calls)


class _LeaveRemote:
    def __init__(self):
        self.calls = []
        self.unknown = set()
        self.auth_failed = set()
        self.state_check_failed = set()
        self.already_left = set()

    def leave_workspace(self, account_id, workspace_id, remote_user_id=None, *,
                        on_authenticated=None, before_leave=None):
        from core.teams.remote import TeamRemoteError

        self.calls.append(account_id)
        if account_id in self.auth_failed:
            raise TeamRemoteError("team_auth_network_failed", "认证网络连接失败", details={
                "request_method": "GET", "request_path": "/backend-api/accounts/check/v4-2023-04-27",
                "failure_kind": "transport_error", "curl_error_code": 7,
            })
        if on_authenticated is not None:
            on_authenticated()
        if account_id in self.state_check_failed:
            raise TeamRemoteError("team_remote_network_failed", "成员关系核验网络失败")
        already_left = account_id in self.already_left
        if not already_left and before_leave is not None:
            before_leave()
        if account_id in self.unknown:
            raise TeamRemoteError("team_member_leave_unconfirmed", "退出结果尚未确认", retryable=True)
        return {"account_id": account_id, "workspace_id": workspace_id, "remote_user_id": remote_user_id,
                "verified": True, "already_left": already_left,
                "checked_at": datetime.now(timezone.utc).isoformat()}
