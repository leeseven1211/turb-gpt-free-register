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


@pytest.mark.parametrize(
    ("section", "field", "value"),
    [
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
    ],
)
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


def test_lifecycle_saves_failed_registration_capture_with_checkpoint_account():
    snapshot = {"capture_kind": "registration", "raw_payload": {"screen": "1536x864"}}
    session = SimpleNamespace(
        proxy="http://proxy.fixture:80",
        _registration_capture_account_id=72,
        _registration_device_snapshot=snapshot,
        close=lambda: None,
    )
    writes = []
    with ExitStack() as stack:
        stack.enter_context(patch("core.email.provider.validate_email_source", return_value="generic_api"))
        stack.enter_context(patch("core.registration.service.report_job_progress"))
        stack.enter_context(patch("core.email.provider.retain_email"))
        stack.enter_context(
            patch(
                "core.accounts.device_capture.persist_captured_snapshot",
                side_effect=lambda *args, **kw: writes.append(args) or {"ok": True},
            )
        )
        result = lifecycle.run_protocol_oss_2_lifecycle(
            "fixture@example.test",
            "Fixture",
            proxy="http://proxy.fixture:80",
            email_source="generic_api",
            _session_factory=lambda **kw: session,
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
        stack.enter_context(
            patch(
                "core.accounts.device_capture.persist_captured_snapshot",
                side_effect=lambda *args, **kw: writes.append(args) or {"ok": True},
            )
        )
        with pytest.raises(StopRequested):
            lifecycle.run_protocol_oss_2_lifecycle(
                "fixture@example.test",
                "Fixture",
                proxy="http://proxy.fixture:80",
                email_source="generic_api",
                _session_factory=lambda **kw: session,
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
            "fixture@example.test",
            "Fixture",
            proxy="http://proxy.fixture:80",
            email_source="generic_api",
            _session_factory=lambda **kw: session,
            _flow_runner=lambda *args, **kw: ["malformed-result"],
        )
    assert result["success"] is False
    assert result["account_id"] is None


@pytest.mark.parametrize(
    "capture_kind,operation",
    [
        ("registration", "registration"),
        ("operation", "registration_resume"),
        ("operation", "registration_login"),
    ],
)
def test_pending_driver_attribution_uses_live_execution_driver_not_snapshot(capture_kind, operation):
    snapshot = {
        "capture_kind": capture_kind,
        "operation": operation,
        "registration_driver": "untrusted-snapshot-value",
        "raw_payload": {"screen": "1536x864"},
    }
    session = SimpleNamespace(
        proxy="http://proxy.fixture:80",
        _registration_capture_account_id=72,
        _registration_device_snapshot=snapshot,
        close=lambda: None,
    )
    attributed = []
    facts = {"attempt_id": 11, "run_id": 21, "job_id": 31, "execution_id": "fixture-execution"}
    with (
        patch("core.email.provider.validate_email_source", return_value="generic_api"),
        patch("core.registration.service.report_job_progress"),
        patch("core.registration.service.registration_fact_context", return_value=facts),
        patch("core.email.provider.retain_email"),
        patch("core.accounts.device_capture.persist_captured_snapshot", return_value={"ok": True}),
        patch(
            "core.storage.accounts.registration_provenance.fill_pending_registration_driver",
            side_effect=lambda *args, **kwargs: attributed.append((args, kwargs))
            or {"updated": True, "reason": "recorded"},
        ),
    ):
        result = lifecycle.run_protocol_oss_2_lifecycle(
            "fixture@example.test",
            "Fixture",
            proxy="http://proxy.fixture:80",
            email_source="generic_api",
            _session_factory=lambda **kw: session,
            _flow_runner=Mock(side_effect=TimeoutError("fixture no mail")),
        )
    assert result["success"] is False
    assert attributed == (
        [
            ((72, "fixture@example.test", "protocol_oss_2"), facts),
        ]
        if capture_kind == "registration"
        else []
    )


def test_pending_driver_attribution_failure_keeps_original_registration_result():
    session = SimpleNamespace(
        proxy="http://proxy.fixture:80",
        _registration_capture_account_id=72,
        _registration_device_snapshot={"capture_kind": "registration", "operation": "registration"},
        close=lambda: None,
    )
    with (
        patch("core.email.provider.validate_email_source", return_value="generic_api"),
        patch("core.registration.service.report_job_progress"),
        patch(
            "core.registration.service.registration_fact_context",
            return_value={
                "attempt_id": 11,
                "run_id": 21,
                "job_id": 31,
                "execution_id": "fixture-execution",
            },
        ),
        patch("core.email.provider.retain_email"),
        patch("core.accounts.device_capture.persist_captured_snapshot", return_value={"ok": True}),
        patch(
            "core.storage.accounts.registration_provenance.fill_pending_registration_driver",
            side_effect=RuntimeError("private-value"),
        ),
    ):
        result = lifecycle.run_protocol_oss_2_lifecycle(
            "fixture@example.test",
            "Fixture",
            proxy="http://proxy.fixture:80",
            email_source="generic_api",
            _session_factory=lambda **kw: session,
            _flow_runner=Mock(side_effect=TimeoutError("fixture no mail")),
        )
    assert result["success"] is False
    assert result["cause_code"] != "registration_checkpoint_failed"
