"""Additive capture must not change protocol registration outcomes or requests."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from copy import deepcopy
import os
from threading import Barrier
from types import SimpleNamespace
from unittest.mock import Mock, patch

from cryptography.fernet import Fernet
import pytest

from core.accounts.device_capture import CaptureCollector
from core.kernels.protocol.protocol_oss_2.upstream import http_client_wreq
from core.kernels.protocol.protocol_oss_2.upstream.auth_flow import AuthFlow
from core.registration.protocol_oss_2 import lifecycle
from tests.registration.test_protocol_oss_2 import registration_run_context, run_flow, upstream
from tests.support_pg import PostgresTestCase


@pytest.fixture(autouse=True)
def no_native_wreq_dependency(monkeypatch):
    monkeypatch.setattr(http_client_wreq, "_HAS_WREQ", True)
    if http_client_wreq.wreq is None:
        monkeypatch.setattr(http_client_wreq, "wreq", SimpleNamespace(
            redirect=SimpleNamespace(Policy=SimpleNamespace(limited=lambda _: None, none=lambda: None)),
        ))


def test_registration_keeps_original_upstream_profile_before_local_merge(upstream):
    session, _, _ = upstream
    session.browser_profile = {"webgl_vendor": "Apple", "local_only": 7}
    result = run_flow(session)
    snapshot = result["device_snapshot"]
    assert snapshot["device_id"] == "fixture-device"
    assert snapshot["profile_source"] == "upstream_registration"
    assert "local_only" not in snapshot["raw_payload"]
    assert "webgl_vendor" not in snapshot["raw_payload"]
    assert snapshot["raw_payload"]["country_code"] == "JP"
    assert session.browser_profile["local_only"] == 7
    assert session._registration_device_snapshot == snapshot


def test_failed_registration_retains_device_capture_before_flow_is_closed(upstream):
    session, transport, _ = upstream
    transport.password_error = TimeoutError("fixture timeout")
    with pytest.raises(Exception):
        run_flow(session)
    snapshot = session._registration_device_snapshot
    assert isinstance(snapshot, dict)
    assert snapshot["raw_payload"]["country_code"] == "JP"
    assert snapshot["device_id"] == "fixture-device"


def test_account_created_before_otp_failure_keeps_capture_account_binding(upstream):
    session, transport, wait = upstream
    wait.side_effect = TimeoutError("fixture no mail")
    def save_checkpoint(**kwargs):
        transport.checkpoints.append(kwargs)
        return {"account_id": 72 if kwargs["state"] == "confirmed" else None,
                "state": kwargs["state"]}

    with patch("core.registration.checkpoints.save_protocol_password_checkpoint",
               side_effect=save_checkpoint):
        with pytest.raises(Exception):
            run_flow(session)
    assert session._registration_capture_account_id == 72
    assert session._registration_device_snapshot["device_id"] == "fixture-device"


def test_capture_initialization_failure_does_not_change_registration(upstream):
    session, _, _ = upstream
    with patch("core.accounts.device_capture.CaptureCollector", side_effect=RuntimeError("private")):
        result = run_flow(session)
    assert result["access_token"] == "fixture-at"
    assert result["password_validated"] is True


def test_resume_capture_does_not_invent_an_original_registration_environment(upstream):
    session, _, _ = upstream
    with registration_run_context(password="fixture-password"):
        result = run_flow(session, existing_password="fixture-password")
    snapshot = result["device_snapshot"]
    assert snapshot["capture_kind"] == "operation"
    assert snapshot["operation"] == "registration_resume"
    assert snapshot["registration_driver"] == ""
    assert snapshot["profile_source"] == "upstream_registration_resume"


def test_signup_that_logs_into_existing_account_keeps_only_operation_capture(upstream):
    session, _, _ = upstream

    def existing(flow, *args, **kwargs):
        flow._is_existing_account = True
        flow._existing_email_verification_mode = "passwordless_login"
        return False

    with patch.object(AuthFlow, "signup", existing):
        result = run_flow(session)
    snapshot = result["device_snapshot"]
    assert snapshot["capture_kind"] == "operation"
    assert snapshot["operation"] == "registration_login"
    assert snapshot["registration_driver"] == ""


def test_confirmed_new_registration_keeps_origin_after_identity_recovery(upstream):
    session, _, _ = upstream
    original_create = AuthFlow.create_account

    def create_then_recover(flow):
        result = original_create(flow)
        # recover_identity uses this flag for its login path after a confirmed create.
        flow._is_existing_account = True
        return result

    with patch.object(AuthFlow, "create_account", create_then_recover):
        result = run_flow(session)
    snapshot = result["device_snapshot"]
    assert snapshot["capture_kind"] == "registration"
    assert snapshot["registration_driver"] == "protocol_oss_2"


def test_wreq_observes_dispatch_once_and_observer_errors_do_not_retry():
    transport = object.__new__(http_client_wreq.WreqSession)
    transport._headers = {"user-agent": "FixtureUA"}
    transport._timeout = 3
    transport._retries = 0
    transport._proxy_obj = None
    transport._emulation = "Chrome152"
    transport._impersonate = "chrome152"
    response = SimpleNamespace(status=200, headers={}, bytes=lambda: b"{}")
    calls = []
    transport._client = SimpleNamespace(get=lambda url, **kw: calls.append((url, kw)) or response)
    transport.cookies = SimpleNamespace(_sync=lambda: None)
    capture = CaptureCollector(
        registration_driver="protocol_oss_2", profile_driver="protocol_oss_2",
        profile_source="upstream_registration", raw_payload={"screen": "1536x864"},
    )
    transport.device_capture = capture
    transport.get("https://auth.openai.com/reset-password?private=fixture",
                  headers={"Accept-Language": "en-US"})
    assert len(calls) == 1
    observed = capture.snapshot(device_id="fixture")["http_observation"]["requests"]
    assert observed[0]["headers"]["accept-language"] == {"state": "sent_value", "value": "en-US"}
    assert "private" not in str(observed)
    transport.device_capture = SimpleNamespace(observe_http=Mock(side_effect=RuntimeError("private")))
    transport.get("https://auth.openai.com/reset-password")
    assert len(calls) == 2


@pytest.mark.parametrize("postprocessing_fails", [False, True])
def test_lifecycle_saves_capture_for_account_even_when_postprocessing_fails(postprocessing_fails):
    snapshot = {"capture_kind": "registration", "raw_payload": {"screen": "1536x864"}}
    session = SimpleNamespace(
        proxy="http://proxy.fixture:80", device_id="fixture-device", browser_profile={},
        _registration_device_snapshot=snapshot, close=lambda: None,
    )
    writes = []
    with ExitStack() as stack:
        stack.enter_context(patch("core.email.provider.validate_email_source", return_value="generic_api"))
        stack.enter_context(patch("core.registration.service.report_job_progress"))
        stack.enter_context(patch("core.registration.service.persist_registration_core", return_value=71))
        stack.enter_context(patch("core.accounts.device_capture.persist_captured_snapshot",
                                  side_effect=lambda *args, **kwargs: writes.append(args) or {"ok": True}))
        stack.enter_context(patch("core.email.provider.retain_email"))
        stack.enter_context(patch.object(
            lifecycle, "_run_local_postprocessing",
            side_effect=RuntimeError("fixture") if postprocessing_fails else None,
            return_value={"postprocess_success": True},
        ))
        result = lifecycle.run_protocol_oss_2_lifecycle(
            "fixture@example.test", "Fixture", proxy="http://proxy.fixture:80",
            email_source="generic_api", _session_factory=lambda **kw: session,
            _flow_runner=lambda *args, **kw: {
                "access_token": "fixture-at", "session_info": {"user": {"email": "fixture@example.test"}},
                "device_snapshot": snapshot,
            },
        )
    assert writes == [(71, "fixture@example.test", snapshot)]
    assert result["account_id"] == 71


def _native_registration_snapshot():
    """保持 DeviceFingerprint 原始结构，不把 Python 投影字段伪装成 native 输入。"""
    raw = {
        "fingerprint_id": "fp_fixture", "browser_type": "chrome", "browser_family": "chrome",
        "country_code": "JP", "browser_version": "146.0.0.0", "chrome_major": "146",
        "chrome_full_version": "146.0.7680.80", "emulation": "Chrome146", "impersonate": "chrome146",
        "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/146.0.0.0",
        "accept_language": "ja-JP,ja;q=0.9,en;q=0.8",
        "sec_ch_ua": '"Chromium";v="146", "Google Chrome";v="146"',
        "sec_ch_ua_mobile": "?0", "sec_ch_ua_platform": '"Windows"',
        "ua_full_version_list": '"Chromium";v="146.0.7680.80"',
        "ua_arch": '"x86"', "ua_bitness": '"64"', "ua_model": '""',
        "ua_platform_version": '"15.0.0"',
        "lang": "ja-JP", "locale": "ja-JP", "lang_full": "ja-JP,ja;q=0.9,en;q=0.8",
        "platform": "Win32", "vendor": "Google Inc.", "hardware_concurrency": 8,
        "device_memory": 8, "max_touch_points": 0, "is_mobile": False, "has_touch": False,
        "device_pixel_ratio": 1.0, "screen_width": 1920, "screen_height": 1080,
        "viewport_w": 1920, "viewport_h": 1080, "timezone": "Asia/Tokyo",
    }
    return {
        "capture_kind": "registration", "operation": "registration",
        "profile_driver": "sentinel_rs", "profile_source": "runtime",
        "registration_driver": "sentinel_rs",
        "generator_version": "sentinel-rs/device-fingerprint-v1/vm-observation-v2",
        "device_id": "native-device", "emulation": "Chrome146",
        "raw_payload": raw,
        "vm_observation": {
            "navigator": {
                "userAgent": raw["user_agent"], "language": "ja-JP",
                "languages": ["ja-JP", "ja", "en"], "platform": "Win32",
                "vendor": "Google Inc.", "hardwareConcurrency": 8,
                "deviceMemory": 8, "maxTouchPoints": 0,
            },
            "screen": {"width": 1920, "height": 1080, "availWidth": 1920,
                       "availHeight": 1080, "colorDepth": 24, "pixelDepth": 24},
            "window": {"innerWidth": 1920, "innerHeight": 1080, "outerWidth": 1920,
                       "outerHeight": 1160, "devicePixelRatio": 1},
            "timezone_iana": None, "timezone_status": "unavailable",
            "webgl_vendor": "Google Inc. (Intel)",
            "webgl_renderer": "ANGLE (Intel, D3D11)",
        },
    }


@pytest.mark.parametrize("postprocessing_fails", [False, True])
def test_rust_registration_projects_native_snapshot_into_profile_store(postprocessing_fails):
    from config.browser import build_browser_environment

    snapshot = _native_registration_snapshot()
    original = deepcopy(snapshot)
    session = SimpleNamespace(
        proxy="http://proxy.fixture:80", device_id="fixture-device", browser_profile={},
        _registration_device_snapshot=snapshot, close=lambda: None,
    )
    profile_writes = []
    with ExitStack() as stack:
        stack.enter_context(patch("core.email.provider.validate_email_source", return_value="generic_api"))
        stack.enter_context(patch("core.email.provider.retain_email"))
        stack.enter_context(patch("core.registration.service.report_job_progress"))
        stack.enter_context(patch("core.registration.service.persist_registration_core", return_value=74))
        stack.enter_context(patch("core.accounts.device_capture.persist_captured_snapshot",
                                  return_value={"ok": True}))
        stack.enter_context(patch("core.storage.accounts.device_profiles.save_profile",
                                  side_effect=lambda *args, **kwargs: profile_writes.append((args, kwargs)) or True))
        stack.enter_context(patch.object(
            lifecycle, "_run_local_postprocessing",
            side_effect=RuntimeError("fixture") if postprocessing_fails else None,
            return_value={"postprocess_success": True},
        ))
        result = lifecycle.run_protocol_oss_2_lifecycle(
            "fixture@example.test", "Fixture", proxy="http://proxy.fixture:80",
            email_source="generic_api", _session_factory=lambda **kw: session,
            _driver_name="sentinel_rs",
            _flow_runner=lambda *args, **kw: {
                "access_token": "fixture-at",
                "session_info": {"user": {"email": "fixture@example.test"}},
                "device_snapshot": snapshot,
            },
        )
    assert result["account_id"] == 74
    assert len(profile_writes) == 1
    args, kwargs = profile_writes[0]
    assert args[0] == 74 and args[1] == "fixture@example.test"
    assert args[2]["device_id"] == "native-device"
    assert args[2]["browser_profile"]["user_agent"].endswith("Chrome/146.0.0.0")
    assert args[2]["browser_profile"]["impersonate"] == "chrome146"
    assert args[2]["impersonate"] == "chrome146"
    assert kwargs["origin"] == "registration_native"
    assert kwargs["overwrite"] is False
    profile = args[2]["browser_profile"]
    assert profile["js_heap_size_limit"] == 4294967296
    assert profile["device_os"] == "Windows"
    assert profile["navigator_language"] == "ja-JP"
    assert profile["navigator_languages"] == ["ja-JP", "ja", "en"]
    assert profile["sec_ch_ua_full_version_list"] == '"Chromium";v="146.0.7680.80"'
    assert profile["viewport_height"] == 1080
    assert profile["outer_height"] == 1160
    assert profile["webgl_vendor"] == "Google Inc. (Intel)"
    assert profile["timezone_iana"] is None
    consumed = build_browser_environment({}, profile)
    assert consumed["user_agent"] == original["raw_payload"]["user_agent"]
    assert consumed["browser_os"] == "Windows"
    assert consumed["navigator_platform"] == "Win32"
    assert consumed["webgl_vendor"] == "Google Inc. (Intel)"
    assert snapshot == original
    assert session.device_id == "fixture-device"
    assert session.browser_profile == {}


@pytest.mark.parametrize(("section", "field", "value"), [
    (None, "profile_source", "local_placeholder"),
    (None, "capture_kind", "operation"),
    (None, "operation", "registration_resume"),
    (None, "generator_version", "unknown-generator"),
    ("raw_payload", "screen_width", None),
    ("raw_payload", "device_pixel_ratio", float("inf")),
    ("raw_payload", "hardware_concurrency", True),
    ("raw_payload", "user_agent", "Mozilla/5.0 (Macintosh) Chrome/146.0.0.0"),
    ("vm_observation", "webgl_vendor", None),
    ("vm_observation", "window", {}),
])
def test_native_registration_profile_rejects_unusable_or_untrusted_capture(section, field, value):
    from core.kernels.rust.sentinel_rs.device_bridge import native_registration_profile

    snapshot = _native_registration_snapshot()
    (snapshot[section] if section else snapshot)[field] = value
    original = deepcopy(snapshot)
    assert native_registration_profile(snapshot) is None
    assert snapshot == original


def test_native_profile_uses_actual_vm_dimensions_without_claiming_unobserved_timezone():
    from core.kernels.rust.sentinel_rs.device_bridge import native_registration_profile

    snapshot = _native_registration_snapshot()
    snapshot["vm_observation"]["screen"]["width"] = 1536
    snapshot["vm_observation"]["window"]["devicePixelRatio"] = 1.25
    snapshot["vm_observation"]["timezone_iana"] = "Asia/Tokyo"
    profile = native_registration_profile(snapshot)
    assert profile["screen_width"] == 1536
    assert profile["device_pixel_ratio"] == 1.25
    assert profile["timezone_iana"] is None


def test_native_profile_rejects_conflicting_vm_user_agent():
    from core.kernels.rust.sentinel_rs.device_bridge import native_registration_profile

    snapshot = _native_registration_snapshot()
    snapshot["vm_observation"]["navigator"]["userAgent"] = "different-UA"
    assert native_registration_profile(snapshot) is None


class NativeRegistrationProfileStorageTests(PostgresTestCase):
    def setUp(self):
        from core.storage import records
        from core.storage.accounts import device_profiles

        self.store = device_profiles
        key = patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()})
        key.start()
        self.addCleanup(key.stop)
        records.init()
        self.email = "native-profile@example.test"
        self.account_id = records.insert_row(records.ACCOUNTS, {"email": self.email})
        self.store.init()

    def test_default_save_still_updates_latest_authenticated_device(self):
        assert self.store.save_profile(
            self.account_id, self.email, {"device_id": "first-device"}, origin="refresh_at",
        )
        assert self.store.save_profile(
            self.account_id, self.email, {"device_id": "new-device"}, origin="password_reset",
        )
        stored = self.store.load_profile(self.account_id, self.email)
        assert stored["device_id"] == "new-device"
        assert stored["source"] == "password_reset"

    def test_registration_fill_preserves_existing_identity_and_ciphertext(self):
        from core.storage import postgres

        original = {"device_id": "existing-device", "browser_profile": {"screen_width": 1234}}
        assert self.store.save_profile(self.account_id, self.email, original, origin="refresh_at")
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT encrypted_payload, source, updated_at FROM {postgres.qualified('account_device_profiles')} "
                        "WHERE account_id=%s", (self.account_id,))
            before = cur.fetchone()
        assert self.store.save_profile(
            self.account_id, self.email, {"device_id": "native-device"},
            origin="registration_native", overwrite=False,
        ) is False
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT encrypted_payload, source, updated_at FROM {postgres.qualified('account_device_profiles')} "
                        "WHERE account_id=%s", (self.account_id,))
            assert cur.fetchone() == before
        assert self.store.load_profile(self.account_id, self.email)["device_id"] == "existing-device"

    def test_concurrent_registration_fill_keeps_one_complete_identity(self):
        ready = Barrier(2)

        def save(device_id):
            ready.wait(timeout=10)
            return self.store.save_profile(
                self.account_id, self.email,
                {"device_id": device_id, "browser_profile": {"user_agent": device_id}},
                origin="registration_native", overwrite=False,
            )

        with ThreadPoolExecutor(max_workers=2) as workers:
            results = list(workers.map(save, ("native-first", "native-second")))
        assert sorted(results) == [False, True]
        stored = self.store.load_profile(self.account_id, self.email)
        assert stored["device_id"] in {"native-first", "native-second"}
        assert stored["browser_profile"]["user_agent"] == stored["device_id"]


def test_lifecycle_saves_failed_registration_capture_with_checkpoint_account():
    snapshot = {"capture_kind": "registration", "raw_payload": {"screen": "1536x864"}}
    session = SimpleNamespace(
        proxy="http://proxy.fixture:80", _registration_capture_account_id=72,
        _registration_device_snapshot=snapshot, close=lambda: None,
    )
    writes = []
    with ExitStack() as stack:
        stack.enter_context(patch("core.email.provider.validate_email_source", return_value="generic_api"))
        stack.enter_context(patch("core.registration.service.report_job_progress"))
        stack.enter_context(patch("core.email.provider.retain_email"))
        stack.enter_context(patch("core.accounts.device_capture.persist_captured_snapshot",
                                  side_effect=lambda *args, **kw: writes.append(args) or {"ok": True}))
        result = lifecycle.run_protocol_oss_2_lifecycle(
            "fixture@example.test", "Fixture", proxy="http://proxy.fixture:80",
            email_source="generic_api", _session_factory=lambda **kw: session,
            _flow_runner=Mock(side_effect=TimeoutError("fixture")),
        )
    assert result["success"] is False
    assert writes == [(72, "fixture@example.test", snapshot)]


def test_cancelled_native_registration_preserves_exception_capture_before_close():
    from core.registration.service import StopRequested

    snapshot = {"capture_kind": "registration", "raw_payload": {"screen": "1536x864"}}
    error = StopRequested("fixture stop")
    error.registration_capture_account_id = 73
    error.device_snapshot = snapshot
    session = SimpleNamespace(proxy="http://proxy.fixture:80", close=lambda: None)
    writes = []
    with ExitStack() as stack:
        stack.enter_context(patch("core.email.provider.validate_email_source", return_value="generic_api"))
        stack.enter_context(patch("core.registration.service.report_job_progress"))
        stack.enter_context(patch("core.accounts.device_capture.persist_captured_snapshot",
                                  side_effect=lambda *args, **kw: writes.append(args) or {"ok": True}))
        with pytest.raises(StopRequested):
            lifecycle.run_protocol_oss_2_lifecycle(
                "fixture@example.test", "Fixture", proxy="http://proxy.fixture:80",
                email_source="generic_api", _session_factory=lambda **kw: session,
                _flow_runner=Mock(side_effect=error),
            )
    assert writes == [(73, "fixture@example.test", snapshot)]


def test_malformed_kernel_result_does_not_let_capture_cleanup_replace_failure():
    session = SimpleNamespace(proxy="http://proxy.fixture:80", close=lambda: None)
    with (
        patch("core.email.provider.validate_email_source", return_value="generic_api"),
        patch("core.registration.service.report_job_progress"),
        patch("core.email.provider.retain_email"),
    ):
        result = lifecycle.run_protocol_oss_2_lifecycle(
            "fixture@example.test", "Fixture", proxy="http://proxy.fixture:80",
            email_source="generic_api", _session_factory=lambda **kw: session,
            _flow_runner=lambda *args, **kw: ["malformed-result"],
        )
    assert result["success"] is False
    assert result["account_id"] is None


@pytest.mark.parametrize("capture_kind,operation", [
    ("registration", "registration"), ("operation", "registration_resume"),
    ("operation", "registration_login"),
])
def test_pending_driver_attribution_uses_live_execution_driver_not_snapshot(capture_kind, operation):
    snapshot = {
        "capture_kind": capture_kind, "operation": operation,
        "registration_driver": "untrusted-snapshot-value", "raw_payload": {"screen": "1536x864"},
    }
    session = SimpleNamespace(
        proxy="http://proxy.fixture:80", _registration_capture_account_id=72,
        _registration_device_snapshot=snapshot, close=lambda: None,
    )
    attributed = []
    facts = {"attempt_id": 11, "run_id": 21, "job_id": 31, "execution_id": "fixture-execution"}
    with (
        patch("core.email.provider.validate_email_source", return_value="generic_api"),
        patch("core.registration.service.report_job_progress"),
        patch("core.registration.service.registration_fact_context", return_value=facts),
        patch("core.email.provider.retain_email"),
        patch("core.accounts.device_capture.persist_captured_snapshot", return_value={"ok": True}),
        patch("core.storage.accounts.registration_provenance.fill_pending_registration_driver",
              side_effect=lambda *args, **kwargs: attributed.append((args, kwargs))
              or {"updated": True, "reason": "recorded"}),
    ):
        result = lifecycle.run_protocol_oss_2_lifecycle(
            "fixture@example.test", "Fixture", proxy="http://proxy.fixture:80",
            email_source="generic_api", _session_factory=lambda **kw: session,
            _flow_runner=Mock(side_effect=TimeoutError("fixture no mail")),
        )
    assert result["success"] is False
    assert attributed == ([
        ((72, "fixture@example.test", "protocol_oss_2"), facts),
    ] if capture_kind == "registration" else [])


def test_pending_driver_attribution_failure_keeps_original_registration_result():
    session = SimpleNamespace(
        proxy="http://proxy.fixture:80", _registration_capture_account_id=72,
        _registration_device_snapshot={"capture_kind": "registration", "operation": "registration"},
        close=lambda: None,
    )
    with (
        patch("core.email.provider.validate_email_source", return_value="generic_api"),
        patch("core.registration.service.report_job_progress"),
        patch("core.registration.service.registration_fact_context", return_value={
            "attempt_id": 11, "run_id": 21, "job_id": 31, "execution_id": "fixture-execution",
        }),
        patch("core.email.provider.retain_email"),
        patch("core.accounts.device_capture.persist_captured_snapshot", return_value={"ok": True}),
        patch("core.storage.accounts.registration_provenance.fill_pending_registration_driver",
              side_effect=RuntimeError("private-value")),
    ):
        result = lifecycle.run_protocol_oss_2_lifecycle(
            "fixture@example.test", "Fixture", proxy="http://proxy.fixture:80",
            email_source="generic_api", _session_factory=lambda **kw: session,
            _flow_runner=Mock(side_effect=TimeoutError("fixture no mail")),
        )
    assert result["success"] is False
    assert result["cause_code"] != "registration_checkpoint_failed"
