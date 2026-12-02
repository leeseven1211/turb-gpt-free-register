"""成员自退沿本人身份发 DELETE，明确回执才能释放本地绑定。"""
from __future__ import annotations

from contextlib import contextmanager
from types import SimpleNamespace
import unittest

from core.operations.runtime import OperationCancelled
from core.operations.task_gateway import OperationLeaseLost
from core.teams.auth import TeamRemoteError
from core.teams.remote import TeamRemoteAdapter


class Response:
    def __init__(self, payload=None, status=200, text=""):
        self.payload, self.status_code, self.text = payload, status, text

    def json(self):
        if isinstance(self.payload, BaseException):
            raise self.payload
        return self.payload


class Session:
    def __init__(self, responses):
        self.responses, self.requests = list(responses), []
        self.events = []
        self.session = SimpleNamespace(delete=self.delete)

    def get_chatgpt_headers(self, **_kwargs):
        return {"accept": "application/json"}

    def send(self, method, url, **kwargs):
        self.events.append(method)
        self.requests.append((method, url, kwargs))
        value = self.responses.pop(0)
        if isinstance(value, BaseException):
            raise value
        return value

    def get(self, url, **kwargs):
        return self.send("GET", url, **kwargs)

    def delete(self, url, **kwargs):
        return self.send("DELETE", url, **kwargs)


class Authentication:
    def __init__(self, session, *, current_workspace="personal", accounts_check=None, error=None):
        self.session = session
        self.current_workspace, self.accounts_check = current_workspace, accounts_check
        self.calls = []
        self.error = error

    @contextmanager
    def open(self, account_id, workspace_id=None):
        self.calls.append((account_id, workspace_id))
        if self.error is not None:
            raise self.error
        yield SimpleNamespace(
            account_id=account_id, email="member@example.test", user_id="user-member",
            access_token="private-test-token", session=self.session,
            session_info={"account": {"id": self.current_workspace}},
            accounts_check=self.accounts_check,
        )


def inventory(*, target=True, deactivated=True, role="standard-user", active=True):
    accounts = {}
    if active:
        accounts["personal"] = {
            "account": {"account_id": "personal", "structure": "personal", "is_deactivated": False},
            "can_access_with_session": True,
        }
    if target:
        accounts["team-a"] = {
            "account": {"account_id": "team-a", "structure": "workspace",
                        "account_user_id": "user-member__team-a",
                        "account_user_role": role, "is_deactivated": deactivated},
            "can_access_with_session": True,
        }
    return {"accounts": accounts}


def member_page(*members, complete=True):
    value = {"items": list(members), "offset": 0, "limit": 100}
    if complete:
        value["total"] = len(members)
    return value


class TeamRemoteLeaveTests(unittest.TestCase):
    def adapter(self, *responses, current_workspace="personal", accounts_check=None,
                authentication_error=None):
        self.http = Session(responses)
        self.auth = Authentication(self.http, current_workspace=current_workspace,
                                   accounts_check=accounts_check, error=authentication_error)
        return TeamRemoteAdapter(auth=self.auth)

    def test_authentication_failure_never_calls_authentication_or_leave_callbacks(self):
        error = TeamRemoteError("team_auth_required", "测试认证失败")
        adapter = self.adapter(authentication_error=error)
        with self.assertRaises(TeamRemoteError) as caught:
            adapter.leave_workspace(
                533, "team-a", "user-member",
                on_authenticated=lambda: self.http.events.append("authenticated"),
                before_leave=lambda: self.http.events.append("before_leave"),
            )
        self.assertIs(error, caught.exception)
        self.assertEqual([], self.http.events)
        self.assertEqual([], self.http.requests)

    def test_preflight_failures_call_authentication_callback_once_without_leave_callback(self):
        mismatched_membership = inventory()
        mismatched_membership["accounts"]["team-a"]["account"]["account_user_id"] = "other-user__team-a"
        cases = (
            ([], "other-user", "account_identity_changed"),
            ([Response(mismatched_membership)], "user-member", "account_identity_changed"),
            ([Response(inventory(active=False))], "user-member", "team_member_leave_active_workspace_required"),
            ([Response(inventory(role="account-owner"))], "user-member", "team_member_leave_deactivated_owner"),
            ([Response(inventory(deactivated=False, role="account-owner")), Response({"owner_count": 1})],
             "user-member", "team_member_leave_last_owner"),
        )
        for responses, user_id, code in cases:
            with self.subTest(code=code, user_id=user_id):
                adapter = self.adapter(*responses)
                with self.assertRaises(TeamRemoteError) as caught:
                    adapter.leave_workspace(
                        533, "team-a", user_id,
                        on_authenticated=lambda: self.http.events.append("authenticated"),
                        before_leave=lambda: self.http.events.append("before_leave"),
                    )
                self.assertEqual(code, caught.exception.code)
                self.assertEqual(1, self.http.events.count("authenticated"))
                self.assertNotIn("before_leave", self.http.events)
                self.assertNotIn("DELETE", self.http.events)

    def test_leave_callback_runs_once_after_owner_checks_and_immediately_before_delete(self):
        adapter = self.adapter(
            Response(inventory(deactivated=False, role="account-owner")),
            Response({"owner_count": 2}), Response(None, 204),
        )
        result = adapter.leave_workspace(
            533, "team-a", "user-member",
            on_authenticated=lambda: self.http.events.append("authenticated"),
            before_leave=lambda: self.http.events.append("before_leave"),
        )
        self.assertTrue(result["verified"])
        self.assertEqual(["authenticated", "GET", "GET", "before_leave", "DELETE"], self.http.events)
        self.assertTrue(self.http.requests[1][1].endswith("/accounts/team-a/users/owner_count"))

    def test_complete_already_left_branch_never_enters_leave_callback(self):
        adapter = self.adapter(
            Response(inventory(target=False)),
            Response(member_page({"id": "another-user", "role": "account-owner"})),
        )
        result = adapter.leave_workspace(
            533, "team-a", "user-member",
            on_authenticated=lambda: self.http.events.append("authenticated"),
            before_leave=lambda: self.http.events.append("before_leave"),
        )
        self.assertTrue(result["already_left"])
        self.assertEqual(["authenticated", "GET", "GET"], self.http.events)

    def test_control_signal_from_leave_callback_prevents_delete_and_keeps_original_signal(self):
        for signal in (OperationCancelled("停止退出任务"), OperationLeaseLost("退出执行租约失效")):
            with self.subTest(signal=type(signal).__name__):
                adapter = self.adapter(Response(inventory()), Response(None, 204))

                def before_leave():
                    self.http.events.append("before_leave")
                    raise signal

                with self.assertRaises(type(signal)) as caught:
                    adapter.leave_workspace(
                        533, "team-a", "user-member",
                        on_authenticated=lambda: self.http.events.append("authenticated"),
                        before_leave=before_leave,
                    )
                self.assertIs(signal, caught.exception)
                self.assertEqual(["authenticated", "GET", "before_leave"], self.http.events)
                self.assertTrue(all(row[0] == "GET" for row in self.http.requests))

    def test_deactivated_member_uses_own_user_and_active_header_with_no_body(self):
        adapter = self.adapter(Response(inventory()), Response(None, 204))
        result = adapter.leave_workspace(533, "team-a", "user-member")
        self.assertEqual("team-a", result["workspace_id"])
        self.assertEqual(533, result["account_id"])
        self.assertEqual("user-member", result["remote_user_id"])
        self.assertTrue(result["verified"])
        self.assertFalse(result["already_left"])
        sent = next(row for row in self.http.requests if row[0] == "DELETE")
        self.assertTrue(sent[1].endswith("/accounts/team-a/users/user-member"))
        self.assertEqual("personal", sent[2]["headers"]["chatgpt-account-id"])
        self.assertNotIn("json", sent[2])
        self.assertNotIn("data", sent[2])

    def test_missing_expected_user_id_is_bound_to_authenticated_self(self):
        adapter = self.adapter(Response(inventory()), Response({}))
        result = adapter.leave_workspace(533, "team-a")
        self.assertEqual("user-member", result["remote_user_id"])
        self.assertTrue(result["verified"])

    def test_successful_delete_accepts_unused_json_scalar_and_array_payload(self):
        for payload in (None, True, []):
            with self.subTest(payload=payload):
                adapter = self.adapter(Response(inventory()), Response(payload))
                self.assertTrue(adapter.leave_workspace(533, "team-a", "user-member")["verified"])

    def test_another_remote_user_is_rejected_before_delete(self):
        adapter = self.adapter()
        with self.assertRaises(TeamRemoteError) as caught:
            adapter.leave_workspace(533, "team-a", "other-user")
        self.assertEqual("account_identity_changed", caught.exception.code)
        self.assertEqual([], self.http.requests)

    def test_mismatched_account_membership_is_rejected_before_delete(self):
        payload = inventory()
        payload["accounts"]["team-a"]["account"]["account_user_id"] = "another-user__team-a"
        adapter = self.adapter(Response(payload))
        with self.assertRaises(TeamRemoteError) as caught:
            adapter.leave_workspace(533, "team-a", "user-member")
        self.assertEqual("account_identity_changed", caught.exception.code)
        self.assertTrue(all(row[0] == "GET" for row in self.http.requests))

    def test_deactivated_owner_has_specific_owner_restriction(self):
        adapter = self.adapter(Response(inventory(role="account-owner")))
        with self.assertRaises(TeamRemoteError) as caught:
            adapter.leave_workspace(533, "team-a", "user-member")
        self.assertEqual("team_member_leave_deactivated_owner", caught.exception.code)
        self.assertTrue(all(row[0] == "GET" for row in self.http.requests))

    def test_active_last_owner_cannot_leave(self):
        adapter = self.adapter(Response(inventory(deactivated=False, role="account-owner")),
                               Response({"owner_count": 1}))
        with self.assertRaises(TeamRemoteError) as caught:
            adapter.leave_workspace(533, "team-a", "user-member")
        self.assertEqual("team_member_leave_last_owner", caught.exception.code)
        self.assertTrue(all(row[0] == "GET" for row in self.http.requests))

    def test_active_owner_with_another_owner_can_leave(self):
        adapter = self.adapter(Response(inventory(deactivated=False, role="account-owner")),
                               Response({"owner_count": 2}), Response(None, 204))
        self.assertTrue(adapter.leave_workspace(533, "team-a", "user-member")["verified"])

    def test_no_existing_active_workspace_cannot_create_a_new_personal_space(self):
        adapter = self.adapter(Response(inventory(active=False)))
        with self.assertRaises(TeamRemoteError) as caught:
            adapter.leave_workspace(533, "team-a", "user-member")
        self.assertEqual("team_member_leave_active_workspace_required", caught.exception.code)
        self.assertEqual(1, len(self.http.requests))

    def test_active_current_session_is_preferred_over_other_active_workspace(self):
        payload = inventory(deactivated=False)
        adapter = self.adapter(Response(payload), Response(None, 204), current_workspace="team-a")
        adapter.leave_workspace(533, "team-a", "user-member")
        sent = next(row for row in self.http.requests if row[0] == "DELETE")
        self.assertEqual("team-a", sent[2]["headers"]["chatgpt-account-id"])

    def test_authentication_accounts_check_is_reused(self):
        adapter = self.adapter(Response(None, 204), accounts_check=inventory())
        adapter.leave_workspace(533, "team-a", "user-member")
        self.assertEqual(["DELETE"], [row[0] for row in self.http.requests])

    def test_complete_member_absence_confirms_already_left_without_delete(self):
        adapter = self.adapter(Response(inventory(target=False)),
                               Response(member_page({"id": "another-user", "role": "account-owner"})))
        result = adapter.leave_workspace(533, "team-a", "user-member")
        self.assertTrue(result["verified"])
        self.assertTrue(result["already_left"])
        self.assertTrue(all(row[0] == "GET" for row in self.http.requests))

    def test_single_accounts_check_absence_and_forbidden_list_still_require_delete_receipt(self):
        adapter = self.adapter(Response(inventory(target=False)), Response({}, 403),
                               Response(None, 204))
        result = adapter.leave_workspace(533, "team-a", "user-member")
        self.assertTrue(result["verified"])
        self.assertFalse(result["already_left"])
        self.assertEqual(1, sum(row[0] == "DELETE" for row in self.http.requests))

    def test_incomplete_member_absence_never_skips_delete(self):
        adapter = self.adapter(Response(inventory(target=False)),
                               Response(member_page(complete=False)), Response(None, 204))
        result = adapter.leave_workspace(533, "team-a", "user-member")
        self.assertFalse(result["already_left"])
        self.assertEqual(1, sum(row[0] == "DELETE" for row in self.http.requests))

    def test_delete_transport_failure_remains_unknown_and_retryable(self):
        adapter = self.adapter(Response(inventory()), ConnectionResetError("测试网络中断"))
        with self.assertRaises(TeamRemoteError) as caught:
            adapter.leave_workspace(533, "team-a", "user-member")
        self.assertEqual("team_member_leave_unconfirmed", caught.exception.code)
        self.assertTrue(caught.exception.retryable)
        self.assertEqual("team_remote_network_failed", caught.exception.details["cause_code"])

    def test_delete_server_failure_is_unknown(self):
        adapter = self.adapter(Response(inventory()), Response({}, 503))
        with self.assertRaises(TeamRemoteError) as caught:
            adapter.leave_workspace(533, "team-a", "user-member")
        self.assertEqual("team_member_leave_unconfirmed", caught.exception.code)

    def test_delete_non_json_reply_is_unknown(self):
        adapter = self.adapter(Response(inventory()),
                               Response(ValueError("响应不是JSON"), text="<html>错误页</html>"))
        with self.assertRaises(TeamRemoteError) as caught:
            adapter.leave_workspace(533, "team-a", "user-member")
        self.assertEqual("team_member_leave_unconfirmed", caught.exception.code)

    def test_delete_not_found_never_proves_departure(self):
        adapter = self.adapter(Response(inventory(target=False)), Response({}, 403), Response({}, 404))
        with self.assertRaises(TeamRemoteError) as caught:
            adapter.leave_workspace(533, "team-a", "user-member")
        self.assertEqual("team_member_leave_rejected", caught.exception.code)
        self.assertEqual(404, caught.exception.http_status)

    def test_delete_rate_limit_has_member_leave_reason(self):
        adapter = self.adapter(Response(inventory()), Response({}, 429))
        with self.assertRaises(TeamRemoteError) as caught:
            adapter.leave_workspace(533, "team-a", "user-member")
        self.assertEqual("team_member_leave_rate_limited", caught.exception.code)

    def test_control_signal_is_not_converted_to_unknown(self):
        adapter = self.adapter(Response(inventory()), OperationCancelled("停止退出任务"))
        with self.assertRaises(OperationCancelled):
            adapter.leave_workspace(533, "team-a", "user-member")

    def test_delete_uses_underlying_browser_transport(self):
        adapter = self.adapter(Response(inventory()), Response(None, 204))
        self.http.delete = None
        result = adapter.leave_workspace(533, "team-a", "user-member")
        self.assertTrue(result["verified"])
        self.assertEqual(1, sum(row[0] == "DELETE" for row in self.http.requests))
