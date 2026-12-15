"""Step 2.2 三大注册内核建档、证据分级、F1/F2/6B 后处理对齐与 Roxy 方案 B 测试。"""
from __future__ import annotations

from contextlib import ExitStack
import os
from types import SimpleNamespace
from unittest.mock import patch

from cryptography.fernet import Fernet

from core.auth.protocol.session import BrowserSession
from core.kernels.protocol.protocol_oss_2.upstream.fingerprint import generate_fingerprint
from core.kernels.rust import sentinel_rs
from core.registration.device_profile_capture import (
    classify_registration_origin,
    project_snapshot_to_device_profile,
)
from core.registration.protocol_oss_2 import lifecycle
from core.registration.roxy_device_profile import persist_roxy_registration_device_profile
from core.storage.accounts import device_profiles
from tests.registration.registration_capture_payload import _native_registration_snapshot
from tests.storage_support import account_record_access, team_registration_records
from tests.support_pg import PostgresTestCase


def _oss2_chrome_snapshot(*, capture_kind="registration", operation="registration", impersonate="chrome145"):
    raw = generate_fingerprint(browser_type="chrome")
    raw["impersonate"] = impersonate
    raw["timezone"] = "Asia/Tokyo"
    return {
        "capture_kind": capture_kind,
        "operation": operation,
        "registration_driver": "protocol_oss_2" if capture_kind == "registration" else "",
        "profile_driver": "protocol_oss_2",
        "profile_source": "upstream_registration",
        "device_id": "oss2-win-did",
        "emulation": impersonate,
        "raw_payload": raw,
    }


def test_classify_origin_and_f2_clean_projections():
    assert classify_registration_origin({"capture_kind": "registration", "operation": "registration", "profile_driver": "sentinel_rs"}) == "registration_native"
    assert classify_registration_origin({"capture_kind": "registration", "operation": "registration", "profile_driver": "protocol_oss_2"}) == "registration_protocol"
    assert classify_registration_origin({"capture_kind": "registration", "operation": "registration", "profile_driver": "browser_roxy"}) == "registration_roxy"
    assert classify_registration_origin({"capture_kind": "operation", "operation": "registration_resume"}) == "registration_resume"
    assert classify_registration_origin({"capture_kind": "operation", "operation": "registration_login"}) == "registration_login"
    assert classify_registration_origin({"capture_kind": "operation", "operation": "other"}, salvaged=True) == "registration_native_salvaged"
    assert classify_registration_origin({"capture_kind": "registration", "operation": "registration", "profile_driver": "sentinel_rs"}, salvaged=True) == "registration_native"

    win_proj = project_snapshot_to_device_profile(_oss2_chrome_snapshot())
    bp = win_proj["browser_profile"]
    assert bp["device_os"] == "Windows"
    assert bp["sec_ch_ua_arch"] == '"x86"'
    assert bp["sec_ch_ua_bitness"] == '"64"'
    assert bp["sec_ch_ua_platform_version"] == '"15.0.0"'
    assert bp["window_feature_flags"]["requestIdleCallback"] == 1
    assert "webgl_renderer" not in bp

    for btype, expected_os, expected_family in (
        ("mac_safari", "macOS", "safari"),
        ("ios_safari", "iOS", "safari"),
        ("firefox", "Windows", "firefox"),
    ):
        raw = generate_fingerprint(browser_type=btype)
        proj = project_snapshot_to_device_profile({
            "capture_kind": "registration", "operation": "registration",
            "profile_driver": "protocol_oss_2", "device_id": f"{btype}-did", "raw_payload": raw,
        })
        assert proj["browser_profile"]["device_os"] == expected_os
        assert proj["browser_profile"]["browser_family"] == expected_family
        assert proj["browser_profile"]["send_client_hints"] is False
        if expected_family == "safari":
            assert proj["browser_profile"]["window_feature_flags"]["requestIdleCallback"] == 0


def test_rust_flow_6b_syncs_session_before_session_info_and_tolerates_sync_error():
    snap = _native_registration_snapshot()
    session = BrowserSession(proxy="http://proxy.invalid:8080", detect_exit_geo=False)
    observed_in_session_info = {}
    try:
        account = SimpleNamespace(
            access_token="fixture-at", password="fixture-pw", totp_secret="",
            account_id=9, cookies=[], device_snapshot=snap,
        )

        def fake_session_info(sess, token, email):
            observed_in_session_info["device_id"] = sess.device_id
            observed_in_session_info["device_os"] = sess.browser_profile.get("device_os")
            observed_in_session_info["impersonate"] = sess.session.impersonate
            observed_in_session_info["header_platform"] = sess.session.headers.get("sec-ch-ua-platform")
            return {"accessToken": token, "user": {"email": email}}

        with (
            patch("core.db.get_generic_api_email_by_email", return_value={"code_url": "http://mail.invalid/code/1"}),
            patch("core.kernels.rust.sentinel_rs.bridge.resolve_binary", return_value="/bin/true"),
            patch("core.kernels.rust.sentinel_rs.bridge.run_registration", return_value=account),
            patch("core.registration.service.snapshot_progress_thread_context", return_value={}),
            patch("core.registration.service.report_job_progress"),
            patch("core.kernels.rust.sentinel_rs.bridge.protocol_enabled", return_value=False),
            patch.object(sentinel_rs, "_session_info", side_effect=fake_session_info),
        ):
            res = sentinel_rs._run_sentinel_rs_flow(
                session, email="rust6b@example.test", name="Rust", birthday="2000-01-01",
                otp_code=None, email_source="generic_api", existing_password=None,
                existing_totp_secret=None, options={"twofa_enabled": False},
            )
        assert res["access_token"] == "fixture-at"
        assert observed_in_session_info == {
            "device_id": "native-device", "device_os": "Windows",
            "impersonate": "chrome146", "header_platform": '"Windows"',
        }
    finally:
        session.close()

    fallback_session = BrowserSession(proxy="http://proxy.invalid:8080", detect_exit_geo=False)
    try:
        orig_did = fallback_session.device_id
        with (
            patch("core.db.get_generic_api_email_by_email", return_value={"code_url": "http://mail.invalid/code/2"}),
            patch("core.kernels.rust.sentinel_rs.bridge.resolve_binary", return_value="/bin/true"),
            patch("core.kernels.rust.sentinel_rs.bridge.run_registration", return_value=account),
            patch("core.registration.service.snapshot_progress_thread_context", return_value={}),
            patch("core.registration.service.report_job_progress"),
            patch("core.kernels.rust.sentinel_rs.bridge.protocol_enabled", return_value=False),
            patch("core.registration.device_profile_capture.sync_postprocess_session", side_effect=RuntimeError("boom")),
            patch.object(sentinel_rs, "_session_info", side_effect=lambda s, t, e: {"device_id": s.device_id, "user": {"email": e}}),
        ):
            res = sentinel_rs._run_sentinel_rs_flow(
                fallback_session, email="rust6b-err@example.test", name="Rust", birthday="2000-01-01",
                otp_code=None, email_source="generic_api", existing_password=None,
                existing_totp_secret=None, options={"twofa_enabled": False},
            )
        assert res["session_info"]["device_id"] == orig_did
    finally:
        fallback_session.close()


class RegistrationDeviceProfileStorageTests(PostgresTestCase):
    def setUp(self):
        self.key_patch = patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()})
        self.key_patch.start()
        self.addCleanup(self.key_patch.stop)
        account_record_access.initialize_record_schema()

    def _new_account(self, email: str) -> int:
        return int(team_registration_records.create_account({"email": email}))

    def test_oss2_new_then_recover_identity_keeps_birth_and_syncs_postprocess(self):
        email = "oss2-recover@example.test"
        aid = self._new_account(email)
        snap = _oss2_chrome_snapshot(capture_kind="registration", operation="registration", impersonate="chrome145")
        session = BrowserSession(proxy="", detect_exit_geo=False)
        postprocess_seen = {}
        try:
            def fake_post(*, session, **_kwargs):
                postprocess_seen["did"] = session.device_id
                postprocess_seen["os"] = session.browser_profile.get("device_os")
                postprocess_seen["tls"] = session.session.impersonate
                postprocess_seen["plat"] = session.session.headers.get("sec-ch-ua-platform")
                return {"postprocess_success": True}

            with ExitStack() as stack:
                stack.enter_context(patch("core.email.provider.validate_email_source", return_value="generic_api"))
                stack.enter_context(patch("core.email.provider.retain_email"))
                stack.enter_context(patch("core.registration.service.report_job_progress"))
                stack.enter_context(patch("core.registration.service.persist_registration_core", return_value=aid))
                stack.enter_context(patch("core.accounts.device_capture.persist_captured_snapshot", return_value={"ok": True}))
                stack.enter_context(patch.object(lifecycle, "_run_local_postprocessing", side_effect=fake_post))
                res = lifecycle.run_protocol_oss_2_lifecycle(
                    email, "Test", proxy="http://proxy.invalid:8080", email_source="generic_api",
                    _driver_name="protocol_oss_2", _session_factory=lambda **kw: session,
                    _flow_runner=lambda *a, **kw: {
                        "access_token": "fixture-at",
                        "session_info": {"user": {"email": email}},
                        "remote_identity": "existing",  # 确认新建后进入 recover_identity
                        "device_snapshot": snap,
                    },
                )
        finally:
            session.close()
        assert res["remote_identity"] == "existing"
        assert postprocess_seen == {
            "did": "oss2-win-did", "os": "Windows", "tls": "chrome145", "plat": '"Windows"',
        }
        stored = device_profiles.load_profile(aid, email)
        assert stored["profile_tier"] == "birth"
        assert stored["source"] == "registration_protocol"
        assert stored["device_id"] == "oss2-win-did"

    def test_resume_and_existing_login_are_strictly_operational(self):
        for operation, expected_source in (
            ("registration_resume", "registration_resume"),
            ("registration_login", "registration_login"),
        ):
            with self.subTest(operation=operation):
                email = f"{operation}@example.test"
                aid = self._new_account(email)
                snap = _oss2_chrome_snapshot(capture_kind="operation", operation=operation)
                session = BrowserSession(proxy="", detect_exit_geo=False)
                try:
                    with ExitStack() as stack:
                        stack.enter_context(patch("core.email.provider.validate_email_source", return_value="generic_api"))
                        stack.enter_context(patch("core.email.provider.retain_email"))
                        stack.enter_context(patch("core.registration.service.report_job_progress"))
                        stack.enter_context(patch("core.registration.service.persist_registration_core", return_value=aid))
                        stack.enter_context(patch("core.accounts.device_capture.persist_captured_snapshot", return_value={"ok": True}))
                        stack.enter_context(patch.object(lifecycle, "_run_local_postprocessing", return_value={"postprocess_success": True}))
                        lifecycle.run_protocol_oss_2_lifecycle(
                            email, "Test", proxy="http://proxy.invalid:8080", email_source="generic_api",
                            _driver_name="protocol_oss_2", _session_factory=lambda **kw: session,
                            _flow_runner=lambda *a, **kw: {
                                "access_token": "fixture-at", "session_info": {"user": {"email": email}}, "device_snapshot": snap,
                            },
                        )
                finally:
                    session.close()
                stored = device_profiles.load_profile(aid, email)
                assert stored["profile_tier"] == "operational"
                assert stored["source"] == expected_source

    def test_rust_salvage_syncs_and_classifies_birth_vs_operational(self):
        for kind, op, expected_tier, expected_source in (
            ("registration", "registration", "birth", "registration_native"),
            ("operation", "registration_login", "operational", "registration_native_salvaged"),
        ):
            email = f"salvage-{kind}@example.test"
            aid = self._new_account(email)
            snap = _native_registration_snapshot()
            snap["capture_kind"], snap["operation"] = kind, op
            err = RuntimeError("timeout after AT")
            err.kernel_account = SimpleNamespace(access_token="salvage-at", password="pw", device_snapshot=snap)
            session = BrowserSession(proxy="", detect_exit_geo=False)
            seen = {}
            try:
                with ExitStack() as stack:
                    stack.enter_context(patch("core.email.provider.validate_email_source", return_value="generic_api"))
                    stack.enter_context(patch("core.email.provider.retain_email"))
                    stack.enter_context(patch("core.registration.service.report_job_progress"))
                    stack.enter_context(patch("core.registration.service.persist_registration_core", return_value=aid))
                    stack.enter_context(patch("core.accounts.device_capture.persist_captured_snapshot", return_value={"ok": True}))
                    stack.enter_context(patch(
                        "core.kernels.rust.sentinel_rs._session_info",
                        side_effect=lambda s, t, e: seen.update(did=s.device_id, os=s.browser_profile.get("device_os")) or {"user": {"email": e}},
                    ))
                    res = lifecycle.run_protocol_oss_2_lifecycle(
                        email, "Test", proxy="http://proxy.invalid:8080", email_source="generic_api",
                        _driver_name="sentinel_rs", _session_factory=lambda **kw: session,
                        _flow_runner=lambda *a, **kw: (_ for _ in ()).throw(err),
                    )
            finally:
                session.close()
            assert res["success"] is True and res["partial_success"] is True
            assert seen == {"did": "native-device", "os": "Windows"}
            stored = device_profiles.load_profile(aid, email)
            assert stored["profile_tier"] == expected_tier
            assert stored["source"] == expected_source

    def test_roxy_option_b_sync_capture_idempotent_and_fault_tolerant(self):
        email = "roxy-b@example.test"
        aid = self._new_account(email)
        scripts = []

        class FakeDriver:
            def get_cookies(self):
                return [{"name": "oai-did", "value": "roxy-did-123", "domain": ".chatgpt.com"}]

            def execute_script(self, script):
                assert "async function" not in script and "await " not in script
                scripts.append(script)
                return {
                    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36",
                    "navigator_platform": "Win32", "navigator_vendor": "Google Inc.",
                    "navigator_language": "en-US", "navigator_languages": ["en-US", "en"],
                    "hardware_concurrency": 8, "device_memory": 8, "max_touch_points": 0,
                    "screen_width": 1920, "screen_height": 1080, "screen_avail_width": 1920, "screen_avail_height": 1040,
                    "outer_width": 1920, "outer_height": 1040, "viewport_width": 1920, "viewport_height": 953,
                    "color_depth": 24, "device_pixel_ratio": 1.0, "timezone_iana": "America/New_York",
                    "js_heap_size_limit": 4294967296, "webgl_vendor": "Google Inc. (NVIDIA)",
                    "webgl_renderer": "ANGLE (NVIDIA, D3D11)",
                    "uad": {"platform": "Windows", "mobile": False, "brands": [{"brand": "Chromium", "version": "146"}]},
                }

        opened = SimpleNamespace(
            profile_id="rp-1", raw={"data": {}},
            device_capture_snapshot={"capture_kind": "registration", "operation": "registration"},
        )
        assert persist_roxy_registration_device_profile(aid, email, FakeDriver(), opened) is True
        assert persist_roxy_registration_device_profile(aid, email, FakeDriver(), opened) is True
        assert len(scripts) == 1
        stored = device_profiles.load_profile(aid, email)
        assert stored["device_id"] == "roxy-did-123"
        assert stored["profile_tier"] == "birth"
        assert stored["source"] == "registration_roxy"
        assert stored["browser_profile"]["device_os"] == "Windows"

        broken = SimpleNamespace(get_cookies=lambda: [], execute_script=lambda _s: (_ for _ in ()).throw(RuntimeError("roxy-err")))
        broken_opened = SimpleNamespace(profile_id="rp-2", raw={"data": {}}, device_capture_snapshot=None)
        assert persist_roxy_registration_device_profile(aid, email, broken, broken_opened) is False
