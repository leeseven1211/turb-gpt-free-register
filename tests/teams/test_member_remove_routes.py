"""母号移出入口的请求契约与管理身份切换保护。"""
from types import SimpleNamespace
from unittest.mock import patch

from flask import Flask
import pytest

from core.storage.teams import repository as store
from core.teams.errors import TeamError
from core.teams.validation import validate_payload
from tests.support_pg import PostgresTestCase
from tests.teams import test_storage_member_leave as leave_storage


def test_remove_http_preserves_decimal_member_ids_and_idempotency(monkeypatch):
    from webui.routes import teams

    calls = []
    receipt = {"accepted": True, "reused": False, "team_id": "9007199254740993",
               "task_id": "9007199254740995", "run_id": "9007199254740997", "status": "queued"}

    def remove(team_id, payload, key):
        calls.append((team_id, payload, key))
        return receipt

    monkeypatch.setattr(teams, "service", SimpleNamespace(remove_members=remove))
    app = Flask(__name__)
    app.register_blueprint(teams.create_teams_blueprint(None))
    response = app.test_client().post(
        "/api/teams/9007199254740993/members/remove",
        json={"member_ids": ["9007199254740999"]},
        headers={"Idempotency-Key": "member-remove-http-request-0001"},
    )
    assert response.status_code == 202
    assert response.get_json()["data"] == receipt
    assert calls == [("9007199254740993", {"member_ids": ["9007199254740999"]},
                      "member-remove-http-request-0001")]


@pytest.mark.parametrize("payload", [{}, {"member_ids": []}, {"member_ids": [1]}, {"member_ids": ["0"]}])
def test_remove_rejects_invalid_fixed_member_ids(payload):
    with pytest.raises(TeamError) as caught:
        validate_payload("member_remove", payload)
    assert caught.value.field == "member_ids"


class TeamMemberRemoveManagerTests(PostgresTestCase):
    setUp = leave_storage.TeamMemberLeaveStorageTests.setUp
    bind = leave_storage.TeamMemberLeaveStorageTests.bind

    def test_cannot_select_a_member_being_removed_as_new_manager(self):
        from core import account_task_store
        from core.storage.operations import store as operations

        with patch.object(account_task_store, "_SCHEMA", self.schema), \
                patch.object(account_task_store, "_READY_KEY", ""):
            account_task_store.init()
            operations.reset_ready()
            operations.init()
            removal = operations.create_runtime_task(
                task_type="team_member_remove", account_id=self.accounts[0],
                email="leave-0@example.test", team_id=self.team["id"], source_system="team_management",
                data={"identity_child": True, "member": {"account_id": self.accounts[1]}},
            )
        probe = store.create_probe(manager_account_id=self.accounts[1])
        probe = store.update_probe(
            probe["id"], status="success", stage="complete",
            workspaces=[{"workspace_id": self.team["workspace_id"], "workspace_type": "team",
                         "role": "owner", "can_manage": True, "capabilities": {}}],
        )
        with self.assertRaises(TeamError) as caught:
            store.patch_team(
                self.team["id"], expected_revision=self.team["revision"],
                changes={"manager_account_id": self.accounts[1]},
                probe_id=probe["id"], probe_revision=probe["revision"],
            )
        self.assertEqual("team_member_remove_in_progress", caught.exception.code)
        cancelled = operations.request_run_cancel(removal["run"]["id"], reason="隔离测试取消")
        self.assertEqual("cancelled", cancelled["status"])
        changed = store.patch_team(
            self.team["id"], expected_revision=self.team["revision"],
            changes={"manager_account_id": self.accounts[1]},
            probe_id=probe["id"], probe_revision=probe["revision"],
        )
        self.assertEqual(self.accounts[1], changed["manager_account_id"])
