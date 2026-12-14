"""管理母号移除成员的精确身份、权限与单次写入边界。"""
from __future__ import annotations

from contextlib import contextmanager
from types import SimpleNamespace
import unittest

from core.operations.runtime import OperationCancelled
from core.operations.task_gateway import OperationLeaseLost
from core.teams.auth import TeamRemoteError
from core.teams.member_remove_remote import remove_member
from core.teams.remote import TeamRemoteAdapter
from tests.teams.test_remote_leave import Response, Session, member_page


def inventory(*, role="account-owner", deactivated=False, confirmed=True, identity="user-manager__team-a"):
    return {"accounts": {"team-a": {
        "account": {"account_id": "team-a", "structure": "workspace", "account_user_id": identity,
                    "account_user_role": role, "is_deactivated": deactivated},
        "can_access_with_session": confirmed,
    }}}


def member(identity, *, role="standard-user", email=None):
    return {"id": identity, "account_user_id": identity + "__team-a", "role": role,
            "email": email or identity + "@example.test"}


MANAGER = member("user-manager", role="account-owner")
TARGET = member("user-target", email="target@example.test")
OTHER = member("user-other")


class Authentication:
    def __init__(self, session, *, error=None):
        self.session, self.error, self.calls = session, error, []

    @contextmanager
    def open(self, account_id, workspace_id=None):
        self.calls.append((account_id, workspace_id))
        if self.error:
            raise self.error
        yield SimpleNamespace(account_id=account_id, email="manager@example.test", user_id="user-manager",
                              access_token="private-test-token", session=self.session,
                              session_info={"account": {"id": "personal"}}, accounts_check=inventory())


class TeamRemoteMemberRemoveTests(unittest.TestCase):
    def adapter(self, *responses, authentication_error=None):
        self.http = Session(responses)
        self.auth = Authentication(self.http, error=authentication_error)
        return TeamRemoteAdapter(auth=self.auth)

    def remove(self, adapter, **kwargs):
        return remove_member(adapter, 223, "team-a", "user-target", email="target@example.test", **kwargs)

    def assert_code(self, code, adapter, **kwargs):
        with self.assertRaises(TeamRemoteError) as caught:
            self.remove(adapter, **kwargs)
        self.assertEqual(code, caught.exception.code)
        return caught.exception

    def test_deactivated_target_uses_only_manager_authentication_and_bodyless_delete(self):
        target = {**TARGET, "is_deactivated": True}
        adapter = self.adapter(Response(inventory()), Response(member_page(MANAGER, target, OTHER)),
                               Response(None, 204), Response(member_page(MANAGER, OTHER)))
        result = self.remove(adapter)
        self.assertEqual([(223, "team-a")], self.auth.calls)
        self.assertTrue(result["verified"])
        self.assertFalse(result["already_removed"])
        self.assertEqual("team-a", result["workspace_id"])
        self.assertEqual(223, result["manager_account_id"])
        self.assertEqual("user-target", result["remote_user_id"])
        self.assertEqual(2, result["remaining_count"])
        self.assertTrue(result["checked_at"])
        writes = [row for row in self.http.requests if row[0] == "DELETE"]
        self.assertEqual(1, len(writes))
        self.assertTrue(writes[0][1].endswith("/accounts/team-a/users/user-target"))
        self.assertEqual("team-a", writes[0][2]["headers"]["chatgpt-account-id"])
        self.assertNotIn("json", writes[0][2])
        self.assertNotIn("data", writes[0][2])

    def test_fresh_inventory_does_not_reuse_cached_owner_permission(self):
        adapter = self.adapter(Response(inventory(role="standard-user")))
        self.assert_code("team_member_remove_permission_denied", adapter)
        self.assertEqual(["GET"], self.http.events)

    def test_deactivated_workspace_is_rejected_before_member_read(self):
        adapter = self.adapter(Response(inventory(deactivated=True)))
        self.assert_code("team_workspace_deactivated", adapter)
        self.assertNotIn("DELETE", self.http.events)

    def test_unconfirmed_manager_and_mismatched_membership_never_delete(self):
        for payload, expected in ((inventory(confirmed=False), "team_member_remove_permission_denied"),
                                  (inventory(identity="another-user__team-a"), "account_identity_changed")):
            with self.subTest(expected=expected):
                adapter = self.adapter(Response(payload))
                self.assert_code(expected, adapter)
                self.assertNotIn("DELETE", self.http.events)

    def test_manager_cannot_remove_self(self):
        adapter = self.adapter(Response(inventory()), Response(member_page(MANAGER, TARGET)))
        with self.assertRaises(TeamRemoteError) as caught:
            remove_member(adapter, 223, "team-a", "user-manager", email=MANAGER["email"])
        self.assertEqual("team_member_remove_manager", caught.exception.code)
        self.assertNotIn("DELETE", self.http.events)

    def test_admin_can_remove_only_a_member(self):
        admin = member("user-manager", role="account-admin")
        owner = member("user-owner", role="account-owner")
        adapter = self.adapter(Response(inventory(role="account-admin")), Response(member_page(admin, owner, TARGET)),
                               Response({}, 200), Response(member_page(admin, owner)))
        self.assertTrue(self.remove(adapter)["verified"])
        for role in ("account-admin", "account-owner", "unknown"):
            with self.subTest(role=role):
                adapter = self.adapter(Response(inventory(role="account-admin")),
                                       Response(member_page(admin, {**TARGET, "role": role})))
                self.assert_code("team_member_remove_permission_denied", adapter)
                self.assertNotIn("DELETE", self.http.events)

    def test_owner_can_remove_another_owner_while_manager_remains(self):
        adapter = self.adapter(Response(inventory()),
                               Response(member_page(MANAGER, {**TARGET, "role": "account-owner"})),
                               Response(None, 204), Response(member_page(MANAGER)))
        self.assertTrue(self.remove(adapter)["verified"])

    def test_latest_member_roles_cannot_remove_the_only_remaining_owner(self):
        # 权限探测后角色可能变化，最新完整成员清单仍需保护唯一 Owner。
        manager = member("user-manager")
        for role in ("account-owner", "standard-user"):
            with self.subTest(target_role=role):
                target = {**TARGET, "role": role}
                adapter = self.adapter(Response(inventory()), Response(member_page(manager, target)))
                self.assert_code("team_member_remove_last_owner", adapter)
                self.assertNotIn("DELETE", self.http.events)

    def test_target_workspace_relation_and_manager_presence_are_required(self):
        cases = ((member_page(MANAGER, {**TARGET, "account_user_id": "other__team-a"}),
                  "team_member_remove_target_changed"),
                 (member_page(TARGET, OTHER), "account_identity_changed"))
        for page, code in cases:
            with self.subTest(code=code):
                adapter = self.adapter(Response(inventory()), Response(page))
                self.assert_code(code, adapter)
                self.assertNotIn("DELETE", self.http.events)

    def test_readback_allows_new_members_without_losing_original_other_members(self):
        newcomer = member("new-user")
        adapter = self.adapter(Response(inventory()), Response(member_page(MANAGER, TARGET, OTHER)),
                               Response(None, 204), Response(member_page(MANAGER, OTHER, newcomer)))
        self.assertEqual(3, self.remove(adapter)["remaining_count"])
        self.assertEqual(1, self.http.events.count("DELETE"))

    def test_incomplete_before_snapshot_never_sends_delete(self):
        adapter = self.adapter(Response(inventory()), Response(member_page(MANAGER, TARGET, complete=False)))
        self.assert_code("team_member_remove_members_incomplete", adapter)
        self.assertNotIn("DELETE", self.http.events)

    def test_email_and_remote_identity_must_match_same_unique_target(self):
        cases = (
            (MANAGER, {**TARGET, "email": "changed@example.test"}),
            (MANAGER, TARGET, member("another-target", email="target@example.test")),
            (MANAGER, member("new-user", email="target@example.test")),
        )
        for rows in cases:
            with self.subTest(rows=len(rows)):
                adapter = self.adapter(Response(inventory()), Response(member_page(*rows)))
                self.assert_code("team_member_remove_target_changed", adapter)
                self.assertNotIn("DELETE", self.http.events)

    def test_complete_target_absence_is_confirmed_without_delete(self):
        adapter = self.adapter(Response(inventory()), Response(member_page(MANAGER, OTHER)))
        result = self.remove(adapter, before_remove=lambda: self.fail("缺席成员不应发送移除请求"))
        self.assertTrue(result["verified"])
        self.assertTrue(result["already_removed"])
        self.assertEqual(2, result["remaining_count"])
        self.assertNotIn("DELETE", self.http.events)

    def test_callbacks_bracket_authentication_and_exact_single_delete(self):
        adapter = self.adapter(Response(inventory()), Response(member_page(MANAGER, TARGET)),
                               Response(None, 204), Response(member_page(MANAGER)))
        self.remove(adapter, on_authenticated=lambda: self.http.events.append("authenticated"),
                    before_remove=lambda: self.http.events.append("before_remove"))
        self.assertEqual(["authenticated", "GET", "GET", "before_remove", "DELETE", "GET"], self.http.events)

    def test_authentication_failure_preserves_error_and_does_not_invoke_callbacks(self):
        error = TeamRemoteError("team_auth_required", "母号认证失败")
        adapter = self.adapter(authentication_error=error)
        with self.assertRaises(TeamRemoteError) as caught:
            self.remove(adapter, on_authenticated=lambda: self.fail("认证失败不应调用回调"),
                        before_remove=lambda: self.fail("认证失败不应删除"))
        self.assertIs(error, caught.exception)
        self.assertEqual([], self.http.requests)

    def test_control_signal_from_before_callback_prevents_delete(self):
        for signal in (OperationCancelled("停止"), OperationLeaseLost("租约失效")):
            with self.subTest(signal=type(signal).__name__):
                adapter = self.adapter(Response(inventory()), Response(member_page(MANAGER, TARGET)))

                def before_remove():
                    raise signal

                with self.assertRaises(type(signal)) as caught:
                    self.remove(adapter, before_remove=before_remove)
                self.assertIs(signal, caught.exception)
                self.assertNotIn("DELETE", self.http.events)

    def test_delete_failure_classifies_rejection_rate_limit_and_uncertainty_without_retry(self):
        cases = ((Response({}, 400), "team_member_remove_rejected"),
                 (Response({}, 429), "team_member_remove_rate_limited"),
                 (Response({}, 500), "team_member_remove_unconfirmed"),
                 (OSError("网络中断"), "team_member_remove_unconfirmed"),
                 (Response(ValueError("无效响应"), text="invalid"), "team_member_remove_unconfirmed"))
        for response, expected in cases:
            with self.subTest(expected=expected):
                adapter = self.adapter(Response(inventory()), Response(member_page(MANAGER, TARGET)), response)
                self.assert_code(expected, adapter)
                self.assertEqual(1, self.http.events.count("DELETE"))

    def test_readback_error_is_unconfirmed_without_replaying_delete(self):
        adapter = self.adapter(Response(inventory()), Response(member_page(MANAGER, TARGET)),
                               Response(None, 204), OSError("回读失败"))
        self.assert_code("team_member_remove_unconfirmed", adapter)
        self.assertEqual(1, self.http.events.count("DELETE"))

    def test_readback_cannot_confirm_target_present_or_other_members_missing(self):
        for after in (member_page(MANAGER, TARGET, OTHER), member_page(MANAGER),
                      member_page(MANAGER, OTHER, complete=False)):
            with self.subTest(after_total=after.get("total")):
                adapter = self.adapter(Response(inventory()), Response(member_page(MANAGER, TARGET, OTHER)),
                                       Response(None, 204), *[Response(after) for _ in range(4)])
                self.assert_code("team_member_remove_unconfirmed", adapter)
                self.assertEqual(1, self.http.events.count("DELETE"))
