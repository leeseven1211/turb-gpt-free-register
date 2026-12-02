"""工作区状态核验聚合只读成员证据，不把账号失效误判为工作区停用。"""
from __future__ import annotations

import base64
import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from core.operations.runtime import OperationCancelled
from core.teams.auth import TeamRemoteError
from core.teams.workspace_status import check_workspace_availability


def _token(*, expired=False):
    payload = {
        "exp": 1 if expired else 4_102_444_800,
        "https://api.openai.com/profile": {"email": "member@example.test"},
        "https://api.openai.com/auth": {"chatgpt_user_id": "user-member"},
    }
    encoded = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    return "eyJhbGciOiJub25lIn0." + encoded + ".test"


class MemberStore:
    def __init__(self, members=()):
        self.members = list(members)
        self.queries = []

    def list_members(self, team_id, query):
        self.queries.append((team_id, query))
        offset = (query["page"] - 1) * query["page_size"]
        return {"items": self.members[offset:offset + query["page_size"]],
                "total": len(self.members)}


class StatusAdapter:
    def __init__(self, outcomes=None):
        self.outcomes = outcomes or {}
        self.calls = []

    def workspace_status(self, account_id, workspace_id, *, reuse_only=False):
        self.calls.append((account_id, workspace_id, reuse_only))
        value = self.outcomes[account_id]
        if isinstance(value, BaseException):
            raise value
        return value


def _status(status, *, reason_code=None, message=None):
    return {
        "status": status, "reason_code": reason_code, "message": message,
        "checked_at": "2026-12-02T01:00:00+00:00",
        "checked_by_account_id": None,
    }


class WorkspaceStatusTests(unittest.TestCase):
    def setUp(self):
        self.team = {"id": 1, "manager_account_id": 2376, "workspace_id": "team-a"}
        self.context = SimpleNamespace(account_id=2376, checkpoint=Mock())
        self.store = MemberStore()
        self.adapter = StatusAdapter()

    def check(self, **kwargs):
        return check_workspace_availability(
            self.context, self.team, adapter=self.adapter, store=self.store,
            account_loader=kwargs.pop("account_loader", lambda _account_id: {}),
            **kwargs,
        )

    def test_deactivated_snapshot_overrides_access_and_membership_flags(self):
        value = self.check(snapshot={
            "workspace": {"workspace_id": "team-a", "is_deactivated": True,
                          "can_access_with_session": True, "membership_confirmed": True},
        })
        self.assertEqual("deactivated", value["status"])
        self.assertEqual("team_workspace_deactivated", value["reason_code"])
        self.assertEqual(2376, value["checked_by_account_id"])
        self.assertEqual([], self.store.queries)
        self.assertEqual([], self.adapter.calls)

    def test_exact_active_snapshot_requires_no_redundant_remote_check(self):
        value = self.check(snapshot={
            "workspace": {"workspace_id": "team-a", "is_deactivated": False,
                          "can_access_with_session": True},
        })
        self.assertEqual("available", value["status"])
        self.assertIsNone(value["reason_code"])
        self.assertEqual([], self.adapter.calls)

    def test_full_member_read_proves_available_for_older_snapshot_shape(self):
        value = self.check(snapshot={
            "workspace": {"workspace_id": "team-a"},
            "members": [], "members_complete": True,
            "members_checked_at": "2026-12-02T01:00:00+00:00",
        })
        self.assertEqual("available", value["status"])

    def test_empty_snapshot_and_manager_deactivation_keep_workspace_unknown(self):
        value = self.check(snapshot={}, error=TeamRemoteError(
            "account_deactivated", "管理账号已停用",
        ))
        self.assertEqual("unknown", value["status"])
        self.assertEqual("account_deactivated", value["reason_code"])
        self.assertEqual(2376, value["checked_by_account_id"])

    def test_exact_workspace_deactivation_error_survives_unreadable_member_lists(self):
        value = self.check(error=TeamRemoteError(
            "team_workspace_deactivated", "远端工作区已停用",
            details={"workspace_id": "team-a", "checked_at": "2026-12-02T01:00:00+00:00",
                     "checked_by_account_id": 2376},
        ))
        self.assertEqual("deactivated", value["status"])
        self.assertEqual(2376, value["checked_by_account_id"])
        self.assertEqual("2026-12-02T01:00:00+00:00", value["checked_at"])
        self.assertEqual([], self.store.queries)

    def test_deactivation_error_for_other_workspace_cannot_classify_target(self):
        value = self.check(error=TeamRemoteError(
            "team_workspace_deactivated", "远端工作区已停用",
            details={"workspace_id": "other-team", "checked_by_account_id": 2376},
        ))
        self.assertEqual("unknown", value["status"])

    def test_associated_member_confirms_real_deactivated_workspace(self):
        self.store = MemberStore([{"account_id": 533}])
        self.adapter = StatusAdapter({533: _status(
            "deactivated", reason_code="team_workspace_deactivated",
        )})
        value = self.check(error=TeamRemoteError("account_deactivated", "管理账号已停用"))
        self.assertEqual("deactivated", value["status"])
        self.assertEqual(533, value["checked_by_account_id"])
        self.assertEqual([(533, "team-a", True)], self.adapter.calls)

    def test_later_deactivated_evidence_overrides_earlier_available_member(self):
        self.store = MemberStore([{"account_id": 533}, {"account_id": 534}])
        self.adapter = StatusAdapter({
            533: _status("available"),
            534: _status("deactivated", reason_code="team_workspace_deactivated"),
        })
        value = self.check(error=TeamRemoteError("team_auth_required", "需要认证"))
        self.assertEqual("deactivated", value["status"])
        self.assertEqual(534, value["checked_by_account_id"])

    def test_member_authentication_failure_keeps_unknown_and_reason(self):
        self.store = MemberStore([{"account_id": 533}])
        self.adapter = StatusAdapter({533: TeamRemoteError(
            "team_auth_network_failed", "读取账号会话时网络失败",
        )})
        value = self.check(error=TeamRemoteError("account_deactivated", "管理账号已停用"))
        self.assertEqual("unknown", value["status"])
        self.assertEqual("team_auth_network_failed", value["reason_code"])
        self.assertEqual(533, value["checked_by_account_id"])

    def test_member_invisibility_never_proves_workspace_deleted(self):
        self.store = MemberStore([{"account_id": 533}])
        self.adapter = StatusAdapter({533: _status(
            "unknown", reason_code="team_workspace_not_visible",
            message="目标工作区对当前账号不可见",
        )})
        value = self.check()
        self.assertEqual("unknown", value["status"])
        self.assertEqual("team_workspace_not_visible", value["reason_code"])

    def test_member_access_failure_cannot_establish_workspace_unavailability(self):
        self.store = MemberStore([{"account_id": 533}])
        self.adapter = StatusAdapter({533: _status(
            "unavailable", reason_code="team_permission_denied",
        )})
        value = self.check()
        self.assertEqual("unknown", value["status"])
        self.assertEqual("team_permission_denied", value["reason_code"])

    def test_inaccessible_snapshot_requires_more_than_inactive_false_flag(self):
        value = self.check(snapshot={
            "workspace": {"workspace_id": "team-a", "is_deactivated": False,
                          "can_access_with_session": False},
        })
        self.assertEqual("unknown", value["status"])

    def test_available_member_evidence_survives_another_member_network_failure(self):
        self.store = MemberStore([{"account_id": 533}, {"account_id": 534}])
        self.adapter = StatusAdapter({
            533: _status("available"),
            534: TeamRemoteError("team_remote_network_failed", "远端请求网络失败"),
        })
        value = self.check()
        self.assertEqual("available", value["status"])
        self.assertEqual(533, value["checked_by_account_id"])

    def test_pagination_deduplicates_manager_and_member_identity(self):
        members = [{"account_id": None}, {"account_id": 2376}]
        members.extend({"account_id": 533} for _ in range(100))
        members.append({"account_id": 534})
        self.store = MemberStore(members)
        self.adapter = StatusAdapter({
            533: _status("unknown", reason_code="team_workspace_not_visible"),
            534: _status("available"),
        })
        value = self.check()
        self.assertEqual("available", value["status"])
        self.assertEqual([533, 534], [call[0] for call in self.adapter.calls])
        self.assertEqual([1, 2], [query[1]["page"] for query in self.store.queries])
        self.assertTrue(all(query[1]["linked"] == "linked" for query in self.store.queries))

    def test_member_with_unexpired_identity_token_is_checked_first(self):
        self.store = MemberStore([{"account_id": 533}, {"account_id": 534}, {"account_id": 535}])
        self.adapter = StatusAdapter({
            533: _status("unknown"),
            534: _status("deactivated", reason_code="team_workspace_deactivated"),
            535: _status("unknown"),
        })
        accounts = {
            533: {"access_token": _token(expired=True)},
            534: {"access_token": _token()},
            535: {},
        }
        value = self.check(account_loader=accounts.get)
        self.assertEqual("deactivated", value["status"])
        self.assertEqual([534], [call[0] for call in self.adapter.calls])

    def test_foreign_snapshot_does_not_prove_target_available(self):
        value = self.check(snapshot={
            "workspace": {"workspace_id": "another-team", "is_deactivated": False,
                          "can_access_with_session": True},
        })
        self.assertEqual("unknown", value["status"])
        self.assertEqual("team_workspace_mismatch", value["reason_code"])

    def test_invalid_remote_status_is_a_classified_unknown(self):
        self.store = MemberStore([{"account_id": 533}])
        self.adapter = StatusAdapter({533: {"status": "anything"}})
        value = self.check()
        self.assertEqual("unknown", value["status"])
        self.assertEqual("team_remote_response_invalid", value["reason_code"])

    def test_unexpected_exception_keeps_private_exception_text_out_of_result(self):
        self.store = MemberStore([{"account_id": 533}])
        self.adapter = StatusAdapter({533: ValueError("私有Token值")})
        value = self.check()
        self.assertEqual("unknown", value["status"])
        self.assertEqual("team_workspace_status_check_failed", value["reason_code"])
        self.assertNotIn("私有", str(value))

    def test_cancelled_member_probe_propagates_without_persisting_unknown(self):
        self.store = MemberStore([{"account_id": 533}])
        self.adapter = StatusAdapter({533: OperationCancelled("测试取消")})
        with self.assertRaises(OperationCancelled):
            self.check()

    def test_return_shape_contains_only_status_evidence_fields(self):
        value = self.check()
        self.assertEqual({
            "status", "reason_code", "message", "checked_at", "checked_by_account_id",
        }, set(value))
        self.assertIsNotNone(value["checked_at"])


if __name__ == "__main__":
    unittest.main()
