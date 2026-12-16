"""共享步骤与统一刷新在内核执行，领域仅提供有限能力并收口。"""
from __future__ import annotations

import ast
import inspect
import json
from pathlib import Path
from http.cookiejar import CookieJar
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest


ROOT = Path(__file__).resolve().parents[2]


def caller_module():
    frame = inspect.currentframe().f_back
    while frame is not None:
        module = frame.f_globals["__name__"]
        if module not in {__name__, "unittest.mock"}:
            return module
        frame = frame.f_back
    raise AssertionError("execution frame missing")


def test_roxy_probe_fetch_executes_in_kernel_and_keeps_legacy_header_patch():
    from core.accounts.liveness.roxy import probe

    observed = []

    class Driver:
        def execute_script(self, script):
            return -480

        def execute_async_script(self, script, endpoint, headers):
            observed.append((caller_module(), script, endpoint, headers))
            return {"status": 401, "body": "expired"}

    with patch.object(probe, "_headers", return_value={"fixture": "old-patch"}) as headers:
        result = probe._execute_probe(Driver(), "synthetic-token", "synthetic-proxy")
    headers.assert_called_once_with("synthetic-token")
    assert observed[0][0] == "core.kernels.browser.roxy.live_check"
    assert "credentials: 'omit'" in observed[0][1]
    assert "redirect: 'manual'" in observed[0][1]
    assert observed[0][2].endswith("?timezone_offset_min=-480")
    assert observed[0][3] == {"fixture": "old-patch"}
    assert result["http_status"] == 401
    assert result["needs_live_check"] is True


def test_shared_password_post_executes_in_kernel_with_explicit_sentinel_capability():
    from core.auth.protocol import auth_steps

    observed = []
    session = SimpleNamespace(get_auth_headers=lambda **kw: {"referer": kw["referer"]})

    def post(url, **kwargs):
        observed.append((caller_module(), url, kwargs))
        return SimpleNamespace(status_code=200, json=lambda: {"continue_url": "next"})

    session.post = post
    with (
        patch.object(auth_steps, "request_sentinel_token", return_value="synthetic-sentinel") as sentinel,
        patch.object(auth_steps, "build_sentinel_header", return_value=("header", "so")) as header,
    ):
        assert auth_steps._password_verify(session, "synthetic-password") == {"continue_url": "next"}
    sentinel.assert_called_once_with(session, "password_verify")
    header.assert_called_once_with(session, "synthetic-sentinel", "password_verify")
    module, endpoint, kwargs = observed[0]
    assert module == "core.kernels.protocol.local.steps.auth_requests"
    assert endpoint == "https://auth.openai.com/api/accounts/password/verify"
    assert kwargs == {
        "headers": {
            "referer": "https://auth.openai.com/log-in/password",
            "openai-sentinel-token": "header",
            "openai-sentinel-so-token": "so",
        },
        "data": json.dumps({"password": "synthetic-password"}, separators=(",", ":")),
        "allow_redirects": False,
    }
    assert len(observed) == 1


def test_shared_otp_kernel_keeps_retry_window_and_source_contract():
    from core.auth.protocol import login_steps
    from core.auth.protocol.openai_auth import EmailOtpInvalidError

    observed = []
    session = object()

    def validate(*args, **kwargs):
        observed.append((caller_module(), args, kwargs))
        if len(observed) == 1:
            raise EmailOtpInvalidError("invalid")
        return {"continue_url": "next"}

    with (
        patch("core.network.at_transport_recovery.current_scope", return_value=None),
        patch.object(login_steps, "wait_for_otp", side_effect=["code-one", "code-two"]) as wait,
        patch.object(login_steps, "validate_email_otp", side_effect=validate),
        patch.object(login_steps, "send_email_otp") as resend,
        patch.object(login_steps.time, "time", return_value=1234.0),
        patch.object(login_steps.time, "sleep"),
    ):
        result = login_steps._validate_with_retry(session, "fixture@example.test", 100.0)
    assert result == {"continue_url": "next"}
    assert [item[0] for item in observed] == [
        "core.kernels.protocol.local.steps.login_otp",
        "core.kernels.protocol.local.steps.login_otp",
    ]
    assert wait.call_args_list[0].kwargs["after_ts"] == 100.0
    assert wait.call_args_list[1].kwargs["after_ts"] == 1234.0
    resend.assert_called_once_with(session)
    assert all(item[2] == {"sentinel_header": None, "so_header": None} for item in observed)


def test_unified_email_pipeline_executes_http_in_kernel_before_domain_closes_session():
    from core.accounts.liveness.protocol import refresh

    email, auth, chat = "fixture@example.test", "https://auth.openai.com", "https://chatgpt.com"
    info = {"accessToken": "synthetic-token", "user": {"email": email, "id": "user-one"},
            "account": {"id": "workspace-one"}}
    target = {"id": 7, "email": email, "user_id": "user-one", "chatgpt_account_id": "workspace-one"}
    observed = []
    session = SimpleNamespace(device_id="fixture-device", proxy="", browser_profile={},
                              session=SimpleNamespace(cookies=CookieJar(), close=MagicMock()))
    session.get_auth_navigate_headers = session.get_chatgpt_navigate_headers = lambda **kw: kw
    session.get_auth_headers = session.get_nextauth_headers = lambda **kw: kw
    callback_url = chat + "/api/auth/callback/openai"

    def get(url, **kwargs):
        observed.append((url, caller_module(), kwargs))
        if url == auth + "/authorize":
            return SimpleNamespace(status_code=302, headers={"location": auth + "/email-verification"})
        payload = info if url == chat + "/api/auth/session" else {}
        return SimpleNamespace(status_code=200, headers={}, json=lambda: payload)

    def post(url, **kwargs):
        observed.append((url, caller_module(), kwargs))
        assert json.loads(kwargs["data"]) == {"code": "synthetic-otp"}
        return SimpleNamespace(status_code=200, json=lambda: {"continue_url": callback_url})

    def authenticated(result, active_session):
        assert active_session is session
        active_session.session.close.assert_not_called()
        observed.append(("authenticated", caller_module(), {}))
        return result

    session.get, session.post = get, post
    with (
        patch.object(refresh.db, "get_account_by_email", return_value=target),
        patch.object(refresh, "get_account_login_credentials", return_value=("", "")),
        patch.object(refresh, "account_email_is_invalid", return_value=False),
        patch.object(refresh, "_network_preflight_with_retry", return_value=(session, auth + "/authorize")),
        patch.object(refresh, "send_email_otp") as send,
        patch.object(refresh, "wait_for_otp", return_value="synthetic-otp") as wait,
    ):
        result = refresh.refresh_access_token(
            email, reuse_session=False, persist_session=False, on_authenticated=authenticated,
        )
    assert result["access_token"] == "synthetic-token"
    assert result["auth_method"] == "email_otp"
    assert [item[0] for item in observed] == [
        auth + "/authorize", auth + "/email-verification", auth + "/api/accounts/email-otp/validate",
        callback_url, chat + "/api/auth/session", "authenticated",
    ]
    assert observed[0][1] == "core.kernels.protocol.local.refresh_at.navigation"
    assert observed[2][1] == "core.kernels.protocol.local.steps.auth_requests"
    assert observed[3][1] == "core.kernels.protocol.local.refresh_at.navigation"
    assert observed[4][1] == "core.kernels.protocol.local.refresh_at.session_state"
    assert observed[5][1] == "core.accounts.liveness.protocol.refresh_support"
    assert all(item[2]["allow_redirects"] is False for item in observed[:-1])
    send.assert_called_once_with(session)
    wait.assert_called_once()
    session.session.close.assert_called_once()


def test_protocol_navigation_kernel_rejects_foreign_redirect_before_next_request():
    from core.accounts.liveness.protocol import refresh

    observed = []

    def get(url, **kwargs):
        observed.append((caller_module(), url, kwargs))
        return SimpleNamespace(status_code=302, headers={"location": "https://foreign.example.test/"})

    session = SimpleNamespace(get=get, get_auth_navigate_headers=lambda **kw: kw)
    with pytest.raises(refresh.ProtocolV2AuthError, match="untrusted_auth_url"):
        refresh._follow(session, "https://auth.openai.com/authorize")
    assert observed == [(
        "core.kernels.protocol.local.refresh_at.navigation",
        "https://auth.openai.com/authorize",
        {"headers": {"referer": "https://chatgpt.com/"}, "allow_redirects": False},
    )]


def test_roxy_login_navigation_executes_in_kernel_and_keeps_selenium_patch():
    from core.accounts.liveness.roxy import flow

    observed = []
    driver = SimpleNamespace(current_url="https://auth.openai.com/log-in/password")

    def navigate(*args, **kwargs):
        observed.append((caller_module(), args, kwargs))

    with patch.object(flow, "_safe_get", side_effect=navigate), patch.object(flow, "_find_any") as find:
        assert flow._open_standard_password_login(driver) is True
    assert observed[0][0] == "core.kernels.browser.roxy.refresh_at"
    assert observed[0][1] == (driver, "https://auth.openai.com/log-in/password")
    assert observed[0][2] == {"timeout": 10, "attempts": 1, "accept_hosts": ("auth.openai.com",)}
    find.assert_called_once_with(driver, ["input[type='password']"], timeout=8)


@pytest.mark.parametrize("relative,has_dependency_records", [
    ("browser/roxy/live_check.py", True),
    ("browser/roxy/refresh_at.py", True),
    ("protocol/local/steps/login_bootstrap.py", True),
    ("protocol/local/steps/login_otp.py", True),
    ("protocol/local/steps/auth_requests.py", True),
    ("protocol/local/steps/auth_mfa.py", True),
    ("protocol/local/steps/auth_email.py", True),
    ("protocol/local/steps/password_navigation.py", True),
    ("protocol/local/refresh_at/navigation.py", True),
    ("protocol/local/refresh_at/session_state.py", True),
    ("protocol/local/refresh_at/authentication.py", True),
    ("protocol/local/refresh_at/authentication_steps.py", False),
])
def test_kernel_execution_has_no_domain_import_or_module_dictionary_escape(relative, has_dependency_records):
    source = ROOT / "core/kernels" / relative
    assert source.is_file(), f"execution kernel missing: {relative}"
    tree = ast.parse(source.read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            assert not (node.module or "").startswith(("core.accounts", "core.storage", "core.registration", "core.codex"))
        elif isinstance(node, ast.Import):
            assert all(not alias.name.startswith(("core.accounts", "core.storage", "core.registration", "core.codex")) for alias in node.names)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id not in {"globals", "exec", "eval", "__import__"}
    dependencies = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name.endswith("Dependencies")]
    if not has_dependency_records:
        # 子步骤接收状态机已冻结的同一有限能力，不重新打开领域入口。
        assert all(any(arg.arg == "_deps" for arg in node.args.kwonlyargs)
                   for node in tree.body if isinstance(node, ast.FunctionDef))
        return
    assert dependencies, "explicit frozen callback dependencies required"
    assert all(any(isinstance(decorator, ast.Call) and any(
        item.arg == "frozen" and isinstance(item.value, ast.Constant) and item.value.value is True
        for item in decorator.keywords
    ) for decorator in node.decorator_list) for node in dependencies)
