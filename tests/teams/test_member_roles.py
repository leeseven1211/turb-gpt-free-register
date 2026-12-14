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
from core.storage.operations import store as operations
from core.teams import service
from core.teams.errors import TeamError
from core.teams.validation import validate_payload
from tests.support_pg import PostgresTestCase
from tests.teams import test_execution as execution_fixture
from tests.storage_support import member_roles_dbfacts1
from tests.teams.member_roles_teammemberroletests_cases1 import TeamMemberRoleTestsCases1
from tests.teams.member_roles_teammemberroletests_cases2 import TeamMemberRoleTestsCases2
from tests.teams.member_roles_remote_fixture import _RoleRemote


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


class TeamMemberRoleTests(TeamMemberRoleTestsCases1, TeamMemberRoleTestsCases2, PostgresTestCase):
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
