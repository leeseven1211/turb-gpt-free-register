"""注册捕获场景；由原测试入口导出。"""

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
from tests.storage_support import team_registration_records
from tests.storage_support import registration_device_capture_dbfacts1
from tests.registration.registration_device_capture_nativeregistrationprofilestoragetests_cases1 import (
    NativeRegistrationProfileStorageTestsCases1,
)
from tests.registration.registration_capture_payload import _native_registration_snapshot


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
        return {"account_id": 72 if kwargs["state"] == "confirmed" else None, "state": kwargs["state"]}

    with patch("core.registration.checkpoints.save_protocol_password_checkpoint", side_effect=save_checkpoint):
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
        registration_driver="protocol_oss_2",
        profile_driver="protocol_oss_2",
        profile_source="upstream_registration",
        raw_payload={"screen": "1536x864"},
    )
    transport.device_capture = capture
    transport.get("https://auth.openai.com/reset-password?private=fixture", headers={"Accept-Language": "en-US"})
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
        proxy="http://proxy.fixture:80",
        device_id="fixture-device",
        browser_profile={},
        _registration_device_snapshot=snapshot,
        close=lambda: None,
    )
    writes = []
    with ExitStack() as stack:
        stack.enter_context(patch("core.email.provider.validate_email_source", return_value="generic_api"))
        stack.enter_context(patch("core.registration.service.report_job_progress"))
        stack.enter_context(patch("core.registration.service.persist_registration_core", return_value=71))
        stack.enter_context(
            patch(
                "core.accounts.device_capture.persist_captured_snapshot",
                side_effect=lambda *args, **kwargs: writes.append(args) or {"ok": True},
            )
        )
        stack.enter_context(patch("core.email.provider.retain_email"))
        stack.enter_context(
            patch.object(
                lifecycle,
                "_run_local_postprocessing",
                side_effect=RuntimeError("fixture") if postprocessing_fails else None,
                return_value={"postprocess_success": True},
            )
        )
        result = lifecycle.run_protocol_oss_2_lifecycle(
            "fixture@example.test",
            "Fixture",
            proxy="http://proxy.fixture:80",
            email_source="generic_api",
            _session_factory=lambda **kw: session,
            _flow_runner=lambda *args, **kw: {
                "access_token": "fixture-at",
                "session_info": {"user": {"email": "fixture@example.test"}},
                "device_snapshot": snapshot,
            },
        )
    assert writes == [(71, "fixture@example.test", snapshot)]
    assert result["account_id"] == 71


@pytest.mark.parametrize("postprocessing_fails", [False, True])
def test_rust_registration_projects_native_snapshot_into_profile_store(postprocessing_fails):
    from config.browser import build_browser_environment

    snapshot = _native_registration_snapshot()
    original = deepcopy(snapshot)
    session = SimpleNamespace(
        proxy="http://proxy.fixture:80",
        device_id="fixture-device",
        browser_profile={},
        _registration_device_snapshot=snapshot,
        close=lambda: None,
    )
    profile_writes = []
    with ExitStack() as stack:
        stack.enter_context(patch("core.email.provider.validate_email_source", return_value="generic_api"))
        stack.enter_context(patch("core.email.provider.retain_email"))
        stack.enter_context(patch("core.registration.service.report_job_progress"))
        stack.enter_context(patch("core.registration.service.persist_registration_core", return_value=74))
        stack.enter_context(patch("core.accounts.device_capture.persist_captured_snapshot", return_value={"ok": True}))
        stack.enter_context(
            patch(
                "core.storage.accounts.device_profiles.save_profile",
                side_effect=lambda *args, **kwargs: profile_writes.append((args, kwargs)) or True,
            )
        )
        stack.enter_context(
            patch.object(
                lifecycle,
                "_run_local_postprocessing",
                side_effect=RuntimeError("fixture") if postprocessing_fails else None,
                return_value={"postprocess_success": True},
            )
        )
        result = lifecycle.run_protocol_oss_2_lifecycle(
            "fixture@example.test",
            "Fixture",
            proxy="http://proxy.fixture:80",
            email_source="generic_api",
            _session_factory=lambda **kw: session,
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
