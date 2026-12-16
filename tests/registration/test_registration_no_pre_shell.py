"""去除注册前置默认外壳后的专项回归：无前置空壳、内核投影直建、Cookie/TLS 迁移、salvage 与切线透传。"""
from __future__ import annotations

from contextlib import ExitStack
from http.cookiejar import Cookie
import json
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from config.browser import validate_browser_profile
import core.auth.protocol.session as proto_session_mod
from core.kernels.protocol.protocol_oss_2.upstream.fingerprint import generate_fingerprint
from core.kernels.rust import sentinel_rs
from core.kernels.rust.sentinel_rs.bridge import BridgeAccount
from core.network.protocol_traffic import ProtocolTrafficCapture
from core.network.wreq_transport import WreqCookies
from core.registration.postprocess_session import RegistrationRunContext, build_postprocess_session
from core.registration.protocol_oss_2 import lifecycle, run_protocol_oss_2_registration, runtime
from core.registration.service import StopRequested
from tests.registration.registration_capture_payload import _native_registration_snapshot


def _cookie(name: str, value: str, *, domain: str = "chatgpt.com", domain_specified: bool = False,
            secure: bool = True, expires: int | None = 1893456000) -> Cookie:
    return Cookie(
        0, name, value, None, False, domain, domain_specified,
        domain_specified and domain.startswith("."), "/", True, secure, expires, expires is None,
        None, None, {}, False,
    )


class _StubTransport:
    def __init__(self, impersonate: str = "chrome145", cookies: list[Cookie] | None = None):
        self.impersonate, self.cookies, self.headers = impersonate, WreqCookies(), {}
        for item in cookies or ():
            self.cookies.jar.set_cookie(item)
        self.proxies = {"http": "http://proxy.invalid:8080", "https": "http://proxy.invalid:8080"}
        self.timeout, self.close_calls = 15, 0

    def close(self) -> None:
        self.close_calls += 1


def _oss2_snapshot(impersonate: str = "chrome145", did: str = "oss2-win-did") -> dict:
    raw = generate_fingerprint(browser_type="chrome")
    raw.update(impersonate=impersonate, timezone="America/Los_Angeles", lang="en-US", lang_full="en-US,en;q=0.9")
    return {
        "capture_kind": "registration", "operation": "registration",
        "registration_driver": "protocol_oss_2", "profile_driver": "protocol_oss_2",
        "profile_source": "upstream_registration", "device_id": did, "emulation": impersonate, "raw_payload": raw,
    }


def _spy_browser_session(created: list):
    orig_cls = proto_session_mod.BrowserSession

    class _SpyBrowserSession(orig_cls):
        def __init__(self, *args, **kwargs):
            self.close_calls = 0
            super().__init__(*args, **kwargs)
            created.append((dict(kwargs), self))

        def close(self):
            self.close_calls += 1
            return super().close()

    return _SpyBrowserSession


def _common_lifecycle_patches(stack: ExitStack, *, account_id: int = 101, captured: dict | None = None) -> list:
    captured_extra = {} if captured is None else captured
    persisted: list[tuple[int, str, dict]] = []
    for target, kw in (
        ("core.email.provider.validate_email_source", {"return_value": "generic_api"}),
        ("core.email.provider.resolve_email_source", {"return_value": "generic_api"}),
        ("core.email.provider.retain_email", {}),
        ("core.registration.service.report_job_progress", {}),
        ("core.db.mark_account_plan_check_skipped", {}),
        ("core.registration.device_profile_capture.persist_registration_device_profile", {"return_value": True}),
    ):
        stack.enter_context(patch(target, **kw))
    stack.enter_context(patch(
        "core.registration.service.persist_registration_core",
        side_effect=lambda *, extra, **_kw: captured_extra.update(extra) or account_id,
    ))
    stack.enter_context(patch(
        "core.accounts.device_capture.persist_captured_snapshot",
        side_effect=lambda aid, email, snap: persisted.append((aid, email, snap)) or {"ok": True},
    ))
    return persisted


def _patch_rust_env(stack: ExitStack, mail_id: int, *, run_reg, read_accts=None) -> None:
    kw = {"side_effect": run_reg} if (isinstance(run_reg, BaseException) or callable(run_reg)) else {"return_value": run_reg}
    for target, kwargs in (
        ("core.db.get_generic_api_email_by_email", {"return_value": {"code_url": f"http://mail.invalid/code/{mail_id}"}}),
        ("core.kernels.rust.sentinel_rs.bridge.resolve_binary", {"return_value": "/bin/true"}),
        ("core.kernels.rust.sentinel_rs.bridge.protocol_enabled", {"return_value": False}),
        ("core.registration.service.snapshot_progress_thread_context", {"return_value": {}}),
        ("core.kernels.rust.sentinel_rs.bridge.run_registration", kw),
    ):
        stack.enter_context(patch(target, **kwargs))
    if read_accts is not None:
        stack.enter_context(patch("core.kernels.rust.sentinel_rs.bridge.read_accounts", return_value=read_accts))


def test_protocol_oss_2_production_entry_skips_pre_shell_and_reuses_transport():
    created, wreq_new_calls, extra_seen, post_seen = [], [], {}, {}
    flow_transport = _StubTransport("chrome145", cookies=[
        _cookie("oai-did", "oss2-win-did", domain="chatgpt.com", domain_specified=False, secure=True, expires=1893456000),
        _cookie("session_tok", "abc", domain="chatgpt.com", domain_specified=False),
    ])
    orig_wreq = proto_session_mod.Session

    with ExitStack() as stack:
        _common_lifecycle_patches(stack, account_id=101, captured=extra_seen)
        stack.enter_context(patch("core.auth.protocol.session.BrowserSession", _spy_browser_session(created)))
        stack.enter_context(patch("core.auth.protocol.session.Session", side_effect=lambda *a, **kw: wreq_new_calls.append(kw) or orig_wreq(*a, **kw)))
        pick_mock = stack.enter_context(patch("core.auth.protocol.session.pick_browser_profile", wraps=proto_session_mod.pick_browser_profile))

        def fake_flow(reg_ctx, **_kwargs):
            assert isinstance(reg_ctx, RegistrationRunContext) and reg_ctx.browser_profile is None and reg_ctx.session is None
            assert len(created) == 0 and pick_mock.call_count == 0
            reg_ctx.session, reg_ctx.device_id = flow_transport, "oss2-win-did"
            return {
                "access_token": "at-oss2", "session_info": {"user": {"email": "oss2@example.test"}},
                "device_snapshot": _oss2_snapshot("chrome145", "oss2-win-did"),
                "device_id": "oss2-win-did", "transport": flow_transport,
            }

        def fake_postprocess(*, session, **_kwargs):
            oai = [c for c in session.session.cookies.jar if c.name == "oai-did" and c.domain == "chatgpt.com"]
            post_seen.update(
                issues=validate_browser_profile(session.browser_profile), reused=(session.session is flow_transport),
                did=session.device_id, oai_scope=[(c.value, c.domain_specified, c.secure, c.expires) for c in oai],
            )
            return {"postprocess_success": True}

        stack.enter_context(patch("core.registration.protocol_oss_2.runtime.run_upstream_protocol", side_effect=fake_flow))
        stack.enter_context(patch.object(lifecycle, "_run_local_postprocessing", side_effect=fake_postprocess))
        res = run_protocol_oss_2_registration(
            "oss2@example.test", "Test User", proxy="http://proxy.invalid:8080", email_source="generic_api",
            registration_options={"twofa_enabled": False, "codex_enabled": False, "plan_check_enabled": False},
        )

    assert res["success"] is True and len(created) == 1 and len(wreq_new_calls) == 0 and pick_mock.call_count == 0
    assert post_seen == {"issues": [], "reused": True, "did": "oss2-win-did", "oai_scope": [("oss2-win-did", False, True, 1893456000)]}
    assert extra_seen["device_id"] == "oss2-win-did"
    bp = extra_seen["browser_profile"]
    assert bp["device_os"] == "Windows" and bp.get("navigator_platform") == "Win32"
    assert not any(tok in json.dumps(bp) for tok in ("Macintosh", "MacIntel", "Apple GPU", "macOS"))
    assert created[0][1].close_calls == 1 and flow_transport.close_calls == 1


def test_build_postprocess_session_migrates_cookies_on_tls_mismatch():
    old_transport = _StubTransport("chrome152", cookies=[
        _cookie("oai-did", "oss2-win-did", domain="chatgpt.com", domain_specified=False, secure=True, expires=1893456111),
        _cookie("__Host-next", "hv1", domain="chatgpt.com", domain_specified=False, secure=True, expires=1893456222),
        _cookie("cf_clearance", "cf1", domain=".chatgpt.com", domain_specified=True, secure=True, expires=1893456333),
    ])
    post = build_postprocess_session(proxy="http://proxy.invalid:8080", device_snapshot=_oss2_snapshot("chrome145", "oss2-win-did"), existing_transport=old_transport)
    try:
        assert old_transport.close_calls == 1 and post.session is not old_transport
        assert post.session.impersonate == "chrome145" and post.chrome_identity["impersonate"] == "chrome145"
        assert validate_browser_profile(post.browser_profile) == []
        jar = list(post.session.cookies.jar)
        host_next = next(c for c in jar if c.name == "__Host-next")
        assert (host_next.domain, host_next.domain_specified, host_next.secure, host_next.expires) == ("chatgpt.com", False, True, 1893456222)
        cf = next(c for c in jar if c.name == "cf_clearance")
        assert cf.domain == ".chatgpt.com" and cf.domain_specified is True
        oai_root = next(c for c in jar if c.name == "oai-did" and c.domain == "chatgpt.com")
        assert (oai_root.value, oai_root.domain_specified, oai_root.secure, oai_root.expires) == ("oss2-win-did", False, True, 1893456111)
    finally:
        post.close()


@pytest.mark.parametrize("kind", ["failure", "stop"])
def test_protocol_oss_2_failure_and_stop_requested_never_create_browser_shell(kind):
    created, flow_transport = [], _StubTransport("chrome145")
    with ExitStack() as stack:
        snapshots = _common_lifecycle_patches(stack, account_id=102)
        stack.enter_context(patch("core.auth.protocol.session.BrowserSession", _spy_browser_session(created)))
        pick_mock = stack.enter_context(patch("core.auth.protocol.session.pick_browser_profile", wraps=proto_session_mod.pick_browser_profile))

        def failing_flow(reg_ctx, **_kwargs):
            reg_ctx.session, reg_ctx._registration_capture_account_id = flow_transport, 55
            err = StopRequested("stop") if kind == "stop" else RuntimeError("step_boom")
            err.device_snapshot = _oss2_snapshot("chrome145", "oss2-win-did")
            raise err

        stack.enter_context(patch("core.registration.protocol_oss_2.runtime.run_upstream_protocol", side_effect=failing_flow))
        if kind == "stop":
            with pytest.raises(StopRequested):
                run_protocol_oss_2_registration("stop@example.test", "Stop", proxy="http://proxy.invalid:8080", email_source="generic_api")
        else:
            res = run_protocol_oss_2_registration("fail@example.test", "Fail", proxy="http://proxy.invalid:8080", email_source="generic_api")
            assert res["success"] is False

    assert len(created) == 0 and pick_mock.call_count == 0 and len(snapshots) == 1 and snapshots[0][0] == 55
    assert flow_transport.close_calls == 1


def test_sentinel_rs_production_entry_skips_pre_shell_and_closes_on_session_info_error():
    created, extra_seen, seen_sessions = [], {}, []
    account = SimpleNamespace(
        access_token="rust-at", password="pw", totp_secret="", account_id=88,
        cookies="oai-did=native-device; __Secure-next-auth.session-token=tok1",
        device_snapshot=_native_registration_snapshot(),
    )

    with ExitStack() as stack:
        _common_lifecycle_patches(stack, account_id=202, captured=extra_seen)
        stack.enter_context(patch("core.auth.protocol.session.BrowserSession", _spy_browser_session(created)))
        _patch_rust_env(stack, 1, run_reg=lambda *_a, **_kw: account if not created else (_ for _ in ()).throw(AssertionError("pre shell")))
        stack.enter_context(patch.object(sentinel_rs, "_session_info", side_effect=lambda s, t, e: seen_sessions.append(s) or {"user": {"email": e}}))
        stack.enter_context(patch.object(lifecycle, "_run_local_postprocessing", side_effect=lambda *, session, **_kw: seen_sessions.append(session) or {"postprocess_success": True}))
        res = sentinel_rs.run_sentinel_rs_registration("rust@example.test", "Rust", proxy="http://proxy.invalid:8080", email_source="generic_api",
                                                     registration_options={"twofa_enabled": False, "codex_enabled": False, "plan_check_enabled": False})

    assert res["success"] is True and len(created) == 1 and seen_sessions[0] is seen_sessions[1]
    assert seen_sessions[0].device_id == "native-device" and seen_sessions[0].browser_profile["device_os"] == "Windows"
    assert seen_sessions[0].session.impersonate == "chrome146" and created[0][1].close_calls == 1
    assert extra_seen["device_id"] == "native-device" and extra_seen["browser_profile"]["device_os"] == "Windows"

    err_created = []
    with ExitStack() as stack:
        stack.enter_context(patch("core.auth.protocol.session.BrowserSession", _spy_browser_session(err_created)))
        stack.enter_context(patch("core.registration.service.report_job_progress"))
        _patch_rust_env(stack, 2, run_reg=account, read_accts=[])
        stack.enter_context(patch.object(sentinel_rs, "_session_info", side_effect=RuntimeError("probe_fail")))
        with pytest.raises(RuntimeError, match="probe_fail"):
            sentinel_rs._run_sentinel_rs_flow(
                RegistrationRunContext(proxy="http://proxy.invalid:8080"), email="rust-err@example.test", name="Rust", birthday="2000-01-01",
                otp_code=None, email_source="generic_api", existing_password=None, existing_totp_secret=None, options={"twofa_enabled": False},
            )
    assert len(err_created) == 1 and err_created[0][1].close_calls == 1


def test_sentinel_rs_failure_vs_salvage_with_at():
    created_fail = []
    with ExitStack() as stack:
        _common_lifecycle_patches(stack, account_id=301)
        stack.enter_context(patch("core.auth.protocol.session.BrowserSession", _spy_browser_session(created_fail)))
        _patch_rust_env(stack, 3, run_reg=RuntimeError("otp_timeout"), read_accts=[])
        res_fail = sentinel_rs.run_sentinel_rs_registration("rfail@example.test", "Rust", proxy="http://proxy.invalid:8080", email_source="generic_api")
    assert res_fail["success"] is False and len(created_fail) == 0

    created_salvage, extra_salvage, probe_seen = [], {}, []
    salvaged_row = BridgeAccount(
        email="rsalvage@example.test", password="pw", access_token="salvage-at", totp_secret="",
        cookies="oai-did=native-device; s=1", status="2fa_failed", account_id=1, device_snapshot=_native_registration_snapshot(),
    )

    def fail_before_salvage(*_a, **_kw):
        assert len(created_salvage) == 0
        raise RuntimeError("2fa_timeout")

    with ExitStack() as stack:
        _common_lifecycle_patches(stack, account_id=302, captured=extra_salvage)
        stack.enter_context(patch("core.auth.protocol.session.BrowserSession", _spy_browser_session(created_salvage)))
        stack.enter_context(patch("core.registration.checkpoints.save_protocol_password_checkpoint", return_value={"account_id": 302}))
        _patch_rust_env(stack, 4, run_reg=fail_before_salvage, read_accts=[salvaged_row])
        stack.enter_context(patch.object(
            sentinel_rs, "_session_info",
            side_effect=lambda s, t, e: probe_seen.append((s.device_id, s.browser_profile["device_os"], s.session.impersonate)) or {"user": {"email": e}},
        ))
        res_salvage = sentinel_rs.run_sentinel_rs_registration("rsalvage@example.test", "Rust", proxy="http://proxy.invalid:8080", email_source="generic_api")

    assert res_salvage["success"] is True and len(created_salvage) == 1
    assert probe_seen == [("native-device", "Windows", "chrome146")]
    assert extra_salvage["device_id"] == "native-device" and created_salvage[0][1].close_calls == 1


def test_route_recovery_propagates_proxy_and_traffic_and_observed_properties():
    old_capture = ProtocolTrafficCapture({"proxy_lease_id": "lease-1"})
    reg_ctx = RegistrationRunContext(proxy="http://old.invalid:8080", protocol_traffic=old_capture)
    transport = _StubTransport("chrome145")
    observed = runtime._ObservedSession(transport, {"proxy": "http://old.invalid:8080", "capture": old_capture, "parent_session": reg_ctx})

    observed.proxies, observed.timeout = {"https": "http://old.invalid:8080"}, 27
    assert observed.proxies == transport.proxies == {"https": "http://old.invalid:8080"} and observed.timeout == transport.timeout == 27

    observed._replace_route(SimpleNamespace(proxy_url="http://new.invalid:8080", lease_id="lease-2"))
    assert reg_ctx.proxy == "http://new.invalid:8080" and reg_ctx.protocol_traffic is not old_capture
    assert reg_ctx.protocol_traffic is not None and reg_ctx.protocol_traffic.correlation.get("proxy_lease_id") == "lease-2"

    reg_ctx.session = transport
    post = build_postprocess_session(proxy=reg_ctx.proxy, device_snapshot=_oss2_snapshot("chrome145", "oss2-win-did"),
                                     existing_transport=reg_ctx.session, protocol_traffic=reg_ctx.protocol_traffic)
    try:
        assert post.proxy == "http://new.invalid:8080" and post.protocol_traffic is reg_ctx.protocol_traffic
    finally:
        post.close()
