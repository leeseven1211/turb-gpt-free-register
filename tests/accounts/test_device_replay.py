"""严格重放的来源契约、传输映射和失败边界。"""
from copy import deepcopy

import pytest

from tests.accounts._device_replay_test_support import (
    _snapshot, _source_vm_build, _source_vm_environment,
)


def test_replay_reports_all_missing_registration_facts():
    from core.accounts.device_replay import validate_registration_snapshot

    result = validate_registration_snapshot(
        {"email": "replay@example.test", "registration_driver": "protocol_oss_2"},
        {}, current_build={},
    )
    assert result.ok is False
    assert {
        "capture_kind", "operation", "email", "registration_driver", "profile_driver",
        "profile_source", "kernel_build", "generator_version", "device_id",
        "emulation", "raw_payload",
    } <= set(result.missing)


def test_replay_rejects_cross_account_cross_kernel_and_changed_build_together():
    from core.accounts.device_replay import validate_registration_snapshot

    snapshot = _snapshot()
    current = deepcopy(snapshot["kernel_build"])
    current["manifest_sha256"] = "c" * 64
    result = validate_registration_snapshot(
        {"email": "other@example.test", "registration_driver": "rust"},
        snapshot, current_build=current,
    )
    assert result.ok is False
    assert {"email", "registration_driver", "kernel_build.manifest_sha256"} <= {
        item["field"] for item in result.differences
    }


def test_replay_preserves_original_values_and_records_screen_mapping(monkeypatch):
    from core.accounts.device_replay import open_replayed_session
    from core.accounts.device_replay import session as replay_session
    from core.kernels.protocol.protocol_oss_2.upstream.http_client_wreq import WreqSession

    snapshot = _snapshot()
    original = deepcopy(snapshot)
    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    session = open_replayed_session(
        {"email": "replay@example.test", "registration_driver": "protocol_oss_2"},
        snapshot, "",
    )
    try:
        assert isinstance(session.session, WreqSession)
        assert session.session._impersonate == "Chrome152"
        assert session.browser_profile["screen_width"] == 1536
        assert session.browser_profile["screen_height"] == 864
        assert session.browser_profile["platform"] == "Win32"
        assert "webgl_renderer" not in session.browser_profile
        assert session._get_common_headers()["accept-language"] == "en-US,en;q=0.9"
        assert "sec-ch-ua-arch" not in session._get_common_headers()
        assert snapshot == original
        assert any(item["source"] == "raw_payload.screen" for item in session.replay_mappings)
    finally:
        session.close()


def test_unknown_emulation_fails_explicitly_instead_of_upstream_fallback(monkeypatch):
    from core.accounts.device_replay import DeviceReplayError, open_replayed_session
    from core.accounts.device_replay import session as replay_session

    snapshot = _snapshot()
    snapshot["emulation"] = "Chrome999"
    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    with pytest.raises(DeviceReplayError) as caught:
        open_replayed_session(
            {"email": "replay@example.test", "registration_driver": "protocol_oss_2"},
            snapshot, "",
        )
    assert caught.value.code == "device_replay_emulation_unsupported"
    assert caught.value.detail["requested_emulation"] == "Chrome999"


def test_sentinel_failure_has_no_synthetic_or_local_vm_fallback(monkeypatch):
    from core.accounts.device_replay import DeviceReplayError, open_replayed_session
    from core.accounts.device_replay import session as replay_session
    from core.kernels.protocol.protocol_oss_2.upstream import sentinel_quickjs

    snapshot = _snapshot()
    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    monkeypatch.setattr(sentinel_quickjs, "get_sentinel_token_via_quickjs", lambda *_a, **_k: None)
    session = open_replayed_session(
        {"email": "replay@example.test", "registration_driver": "protocol_oss_2"}, snapshot, "",
    )
    try:
        with pytest.raises(DeviceReplayError) as caught:
            session.request_reset_sentinel("password_reset")
        assert caught.value.code == "device_replay_sentinel_failed"
    finally:
        session.close()


def test_store_verified_binding_is_accepted_but_wrong_account_id_is_rejected():
    from core.accounts.device_replay import validate_registration_snapshot

    snapshot = _snapshot()
    snapshot.pop("email")
    snapshot["binding"] = {"account_id": 81, "normalized_email": "replay@example.test"}
    account = {"id": 81, "email": "replay@example.test", "registration_driver": "protocol_oss_2"}
    assert validate_registration_snapshot(account, snapshot, snapshot["kernel_build"]).ok
    account["id"] = 82
    result = validate_registration_snapshot(account, snapshot, snapshot["kernel_build"])
    assert result.ok is False
    assert "binding.account_id" in {item["field"] for item in result.differences}


def test_unknown_provenance_and_invalid_timezone_are_reported_before_transport(monkeypatch):
    from core.accounts.device_replay import validate_registration_snapshot

    snapshot = _snapshot()
    snapshot["generator_version"] = "unknown"
    snapshot["device_id"] = "unknown"
    snapshot["raw_payload"]["timezone"] = "Unknown/Invented_Zone"
    snapshot["raw_payload"]["hardware_concurrency"] = float("nan")
    result = validate_registration_snapshot(
        {"email": "replay@example.test", "registration_driver": "protocol_oss_2"},
        snapshot, snapshot["kernel_build"],
    )
    assert {"generator_version", "device_id"} <= set(result.missing)
    assert {"raw_payload.timezone", "raw_payload.hardware_concurrency"} <= {
        item["field"] for item in result.differences
    }


@pytest.mark.parametrize("container,field,value,expected", [
    ("kernel_build", "sources", ["unknown"], "kernel_build.sources"),
    ("raw_payload", "lang_full", ["en-US"], "raw_payload.lang_full"),
    ("raw_payload", "vendor", None, "raw_payload.vendor"),
])
def test_malformed_snapshot_fields_are_concrete_validation_errors(container, field, value, expected):
    from core.accounts.device_replay import validate_registration_snapshot

    snapshot = _snapshot()
    snapshot[container][field] = value
    result = validate_registration_snapshot(
        {"email": "replay@example.test", "registration_driver": "protocol_oss_2"},
        snapshot, snapshot["kernel_build"],
    )
    assert result.ok is False
    assert expected in result.missing or expected in {item["field"] for item in result.differences}


def test_whitespace_email_and_device_are_reported_missing():
    from core.accounts.device_replay import validate_registration_snapshot

    snapshot = _snapshot()
    snapshot["email"] = "   "
    snapshot["device_id"] = "   "
    result = validate_registration_snapshot(
        {"email": "real@example.test", "registration_driver": "protocol_oss_2"},
        snapshot, snapshot["kernel_build"],
    )
    assert result.ok is False
    assert {"email", "device_id"} <= set(result.missing)
