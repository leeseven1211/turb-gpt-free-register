"""改密导航诊断只返回有限观察，不回显页面或会话私有资料。"""
import base64
import json
from types import SimpleNamespace

import pytest

from core.accounts.password_setup.reset_navigation_evidence import reset_navigation_evidence
from tests.auth.protocol_session_initializer_support import control_signal

AUTH = "https://auth.openai.com"


def response(url=AUTH + "/reset-password", text="", history=()):
    return SimpleNamespace(url=url, text=text, status_code=200, history=list(history))


def session(*items):
    return SimpleNamespace(session=SimpleNamespace(cookies=list(items)))


def material(payload, *, domain="auth.openai.com", expires=None):
    encoded = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    return SimpleNamespace(name="oai-client-auth-session", value=encoded + ".signature", domain=domain, expires=expires)


def test_private_query_body_fields_and_dynamic_paths_never_leave_evidence():
    private = "private-person@example.test"
    body = (
        '<form method="post" action="/api/accounts/password/send-otp?email=' + private + '">'
        '<input name="password" value="private-credential"><div data-page="password_reset"></div>'
        '<button formaction="/mfa-challenge/private-factor">continue</button></form>'
    )
    result = reset_navigation_evidence(
        session(), response(AUTH + "/?state=private-state"), response(text=body),
        entry_landing=AUTH + "/private-user-id", reset_referer=AUTH + "/?email=" + private,
    )

    assert result["selected_entry"] == {"host": "auth.openai.com", "path": "other"}
    assert result["entry"]["path"] == "/"
    assert result["reset"]["form_present"] is True
    assert result["reset"]["post_form_present"] is True
    assert result["reset"]["action_paths"] == ["/api/accounts/password/send-otp"]
    assert result["reset"]["page_types"] == ["password_reset"]
    serialized = json.dumps(result)
    for value in (private, "private-state", "private-credential", "private-factor", "private-user-id"):
        assert value not in serialized


@pytest.mark.parametrize("url", [
    "https://evil.example/reset-password", "http://auth.openai.com/reset-password",
    "https://person:credential@auth.openai.com/reset-password",
    "https://auth.openai.com:8443/reset-password", "https://auth.openai.com\\@evil.example/reset-password",
])
def test_untrusted_origins_do_not_contribute_page_actions_or_body(url):
    result = reset_navigation_evidence(session(), response(url), response(url, '<form action="/reset-password">'))

    assert result["entry"]["host"] == result["reset"]["host"] == "other"
    assert result["reset"]["html_inspected"] is False
    assert result["reset"]["action_paths"] == []


def test_context_only_emits_known_modes_and_page_types_as_unverified_facts():
    payload = {"oai-client-auth-session": {
        "session_id": "private-session", "email": "private@example.test", "mode": "login",
        "auth_session_mode": "private-unknown-mode", "page": {"type": "password_reset"},
    }}
    result = reset_navigation_evidence(session(material(payload)), response(), response())

    assert result["local_context"] == {
        "context_present": True, "context_state": "decoded", "context_verified": False,
        "context_modes": ["login"], "context_page_types": ["password_reset"], "login_material_present": False,
        "username_present": False, "email_present": True, "session_id_present": True, "is_missing_session": False,
    }
    assert "private" not in json.dumps(result)


def test_invalid_foreign_expired_and_multiple_contexts_are_bounded_observations():
    bad = material({"mode": "login"})
    bad.value = "not-base64.sensitive-value"
    foreign = material({"mode": "signup"}, domain="evil.example")
    expired = material({"mode": "signup"}, expires=1)
    result = reset_navigation_evidence(session(bad, foreign, expired), response(), response())
    assert result["local_context"]["context_state"] == "undecodable"
    assert result["local_context"]["context_modes"] == []

    result = reset_navigation_evidence(
        session(material({"mode": "login"}), material({"mode": "signup"})), response(), response(),
    )
    assert result["local_context"]["context_state"] == "multiple"
    assert result["local_context"]["context_modes"] == ["login", "signup"]


def test_redirect_history_is_limited_and_never_uses_location_query_or_body():
    history = [response(AUTH + "/authorize?state=private") for _ in range(20)]
    result = reset_navigation_evidence(session(), response(history=history), response())
    assert result["entry"]["history_truncated"] is True
    assert len(result["entry"]["redirect_chain"]) == 13
    assert "private" not in json.dumps(result)


def test_inspection_failure_does_not_change_authentication_outcome():
    result = reset_navigation_evidence(SimpleNamespace(), response(), response())
    assert result["local_context"] == {"inspection_state": "unavailable"}
    assert result["reset"]["status"] == 200


def test_jwt_context_and_official_missing_username_marker_remain_boolean_only():
    header = base64.urlsafe_b64encode(b'{"alg":"HS256","typ":"JWT"}').decode().rstrip("=")
    source = material({"username": "private@example.test", "session_id": "private-id", "is_missing_session": True,
                       "page": {"type": "reset_password_start"}})
    source.value = header + "." + source.value
    result = reset_navigation_evidence(
        session(source), response(), response(text='<div data-page="reset_password_start">reset_password_missing_username</div>'),
    )
    assert result["local_context"]["context_page_types"] == ["reset_password_start"]
    assert result["local_context"]["username_present"] is True
    assert result["local_context"]["email_present"] is False
    assert result["local_context"]["session_id_present"] is True
    assert result["local_context"]["is_missing_session"] is True
    assert result["reset"]["missing_username_marker_present"] is True
    assert result["reset"]["page_types"] == ["reset_password_start"]
    assert "private" not in json.dumps(result)


class GuardedIterable:
    def __init__(self, item, limit):
        self.item = item
        self.limit = limit
        self.read_count = 0

    def __iter__(self):
        return self

    def __next__(self):
        if self.read_count >= self.limit:
            raise AssertionError("诊断遍历超过约定上限")
        self.read_count += 1
        return self.item


def test_history_does_not_read_fourteenth_item_from_guarded_iterator():
    current = response()
    guarded = GuardedIterable(response(AUTH + "/authorize"), 13)
    current.history = guarded

    result = reset_navigation_evidence(session(), current, response())

    assert guarded.read_count == 13
    assert result["entry"]["history_truncated"] is True
    assert result["entry"]["status"] == 200


def test_local_jar_does_not_read_two_hundred_and_first_item_from_guarded_iterator():
    guarded = GuardedIterable(SimpleNamespace(domain="auth.openai.com", name="other", expires=None), 200)
    current = SimpleNamespace(session=SimpleNamespace(cookies=guarded))

    result = reset_navigation_evidence(current, response(), response())

    assert guarded.read_count == 200
    assert result["local_context"]["context_state"] == "absent"


@pytest.mark.parametrize("kind", ["cancelled", "cancellation", "lease_lost", "pending", "conflict", "fenced", "cleanup"])
@pytest.mark.parametrize("wrapped", [False, True])
def test_direct_and_wrapped_control_getter_preserves_original_exception(kind, wrapped):
    primary = control_signal(kind)
    error = RuntimeError("合成观察字段读取失败") if wrapped else primary
    if wrapped:
        error.__cause__ = primary

    class FailingMaterialGetter:
        @property
        def cookies(self):
            raise error

    with pytest.raises(type(primary)) as caught:
        reset_navigation_evidence(SimpleNamespace(session=FailingMaterialGetter()), response(), response())

    assert caught.value is primary
