"""真实 Team 服务与 HTTP 的非空响应契约；仅使用隔离合成数据。"""
from __future__ import annotations

from datetime import datetime
from unittest.mock import patch

from flask import Flask

from core.teams import execution
from tests.support_pg import PostgresTestCase
from tests.teams import test_service as service_support
from tests.teams.test_http_routes import _assert_response_contract
from webui.routes.teams import create_teams_blueprint
from tests.storage_support import team_registration_records
from tests.storage_support import service_shapes_dbfacts1
from tests.teams.service_shapes_teamserviceshapetests_cases1 import TeamServiceShapeTestsCases1


class TeamServiceShapeTests(TeamServiceShapeTestsCases1, PostgresTestCase):
    """借用服务夹具，不继承并重新执行其已有测试。"""

    bind = service_support.TeamServiceTests.bind

    def setUp(self):
        service_support.TeamServiceTests.setUp(self)
        self.enterContext(patch(
            "core.teams.remote.TeamRemoteAdapter._request",
            side_effect=AssertionError("响应契约测试不得请求远端"),
        ))
        self.enterContext(patch(
            "core.teams.auth.TeamAuthenticator.open",
            side_effect=AssertionError("响应契约测试不得恢复远端认证"),
        ))
        app = Flask(__name__)
        app.register_blueprint(create_teams_blueprint(None))
        self.client = app.test_client()

    def request_data(self, method, path, payload=None, *, status=200, key=None):
        response = getattr(self.client, method)(
            path, json=payload,
            headers={"Idempotency-Key": key} if key else {},
        )
        self.assertEqual(status, response.status_code, response.get_json())
        _assert_response_contract(response, method, path.split("?", 1)[0])
        return response.get_json()["data"]

    def assert_local_id(self, value):
        self.assertIsInstance(value, str)
        self.assertRegex(value, r"^[1-9][0-9]*$")

    def snapshot(self, team_id, *, members, invitations, seats=None, **references):
        team = self.repository.get_team(team_id)
        return self.repository.apply_sync_snapshot(
            team_id, workspace_id=team["workspace_id"],
            manager_account_id=team["manager_account_id"],
            manager_revision=team["manager_revision"],
            members=members, invitations=invitations, purchased_seats=seats,
            members_complete=True, invitations_complete=True, **references,
        )

    def pending_invitations(self):
        team = self.bind()["team"]
        ids = team_registration_records.seed_accounts( [
            {"email": f"shape-member-{index}@example.test", "password": "test-only-password"}
            for index in range(2)
        ])
        members = [{
            "remote_user_id": "shape-manager", "email": "manager@example.test",
            "account_id": self.account_id, "role": "owner",
        }]
        invitations = [{
            "remote_invitation_id": f"shape-invitation-{index}",
            "email": f"shape-member-{index}@example.test", "invitation_state": "pending",
        } for index in range(2)]
        self.snapshot(team["id"], members=members, invitations=invitations)
        rows = self.repository.list_invitations(team["id"])["items"]
        by_account = {row["account_id"]: row for row in rows}
        return team, members, invitations, [by_account[value] for value in ids]
