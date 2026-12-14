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
from core.storage.operations import store as operations
from core.teams import execution_common, member_leave, service
from core.teams.errors import TeamError
from core.teams.validation import validate_payload
from tests.support_pg import PostgresTestCase
from tests.teams import test_execution as execution_fixture
from tests.storage_support import team_registration_records
from tests.storage_support import member_leaves_dbfacts1
from tests.teams.member_leaves_teammemberleavetests_cases1 import TeamMemberLeaveTestsCases1
from tests.teams.member_leaves_teammemberleavetests_cases2 import TeamMemberLeaveTestsCases2
from tests.teams.member_leaves_remote_fixture import _LeaveRemote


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


class TeamMemberLeaveTests(TeamMemberLeaveTestsCases1, TeamMemberLeaveTestsCases2, PostgresTestCase):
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
        with patch.object(execution_common, "remote_adapter", return_value=remote):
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
