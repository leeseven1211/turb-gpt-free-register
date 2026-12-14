"""Device observations keep raw facts separate and never carry credentials."""
from copy import deepcopy
from unittest.mock import Mock

from core.accounts import device_capture


def test_snapshot_preserves_raw_values_and_detaches_mutable_inputs():
    raw = {"screen": "1536x864", "ua_model": "", "device_memory": None}
    snapshot = device_capture.build_snapshot(
        capture_kind="registration", operation="registration",
        registration_driver="protocol_oss_2", profile_driver="protocol_oss_2",
        profile_source="upstream_registration", device_id="device-fixture",
        raw_payload=raw, kernel_build={"manifest_sha256": "fixture"},
    )
    raw["screen"] = "1920x1080"
    assert snapshot["raw_payload"] == {
        "screen": "1536x864", "ua_model": "", "device_memory": None,
    }
    assert snapshot["observation_status"] == "partial"


def test_http_observer_keeps_header_state_scope_and_drops_secrets():
    capture = device_capture.CaptureCollector(
        registration_driver="protocol_oss_2", profile_driver="protocol_oss_2",
        profile_source="upstream_registration", raw_payload={"screen": "1536x864"},
    )
    capture.observe_http(
        "POST", "https://auth.openai.com/api/accounts/user/register?secret=private",
        {"User-Agent": "FixtureUA", "Accept-Language": "", "Authorization": "Bearer private",
         "Cookie": "private=value", "sec-ch-ua-platform": '"Windows"'},
        emulation="Chrome152",
    )
    observed = capture.snapshot(device_id="fixture-device")["http_observation"]
    request = observed["requests"][0]
    assert request["host"] == "auth.openai.com"
    assert request["request_category"] == "password_create"
    assert request["headers"]["user-agent"] == {"state": "sent_value", "value": "FixtureUA"}
    assert request["headers"]["accept-language"] == {"state": "sent_empty", "value": ""}
    assert request["headers"]["sec-ch-ua-arch"] == {"state": "not_observed"}
    assert observed["native_defaults_not_observed"] is True
    assert "private" not in str(observed)


def test_collector_snapshots_do_not_change_when_later_observations_arrive():
    capture = device_capture.CaptureCollector(
        registration_driver="protocol_oss_2", profile_driver="protocol_oss_2",
        profile_source="upstream_registration", raw_payload={"screen": "1536x864"},
    )
    capture.observe_vm({"webgl": {"vendor": "Intel"}}, action="requirements")
    first = capture.snapshot(device_id="fixture")
    original = deepcopy(first)
    capture.observe_vm({"webgl": {"vendor": "Other"}}, action="solve")
    assert first == original
    assert first["vm_observation"]["observations"][0]["environment"]["webgl"]["vendor"] == "Intel"


def test_failed_vm_probe_is_not_reported_as_observed_environment():
    capture = device_capture.CaptureCollector(
        registration_driver="protocol_oss_2", profile_driver="protocol_oss_2",
        profile_source="upstream_registration", raw_payload={"screen": "1536x864"},
    )
    capture.observe_vm({"observation_status": "failed", "diagnostic": "vm_capture_failed"})
    snapshot = capture.snapshot(device_id="fixture")
    assert snapshot["vm_observation"]["status"] == "partial"
    assert snapshot["observation_status"] == "partial"


def test_persistence_failure_is_safe_and_keeps_snapshot(monkeypatch):
    from core.storage.accounts import device_snapshots

    def fail(*args, **kwargs):
        raise RuntimeError("postgres://credential@private-host")

    monkeypatch.setattr(device_snapshots, "save_snapshot", fail)
    snapshot = {"capture_kind": "registration", "raw_payload": {"screen": "1536x864"}}
    assert device_capture.persist_captured_snapshot(7, "fixture@example.test", snapshot) == {
        "ok": False, "diagnostic": "device_snapshot_persist_failed",
        "error_type": "RuntimeError",
    }
    assert snapshot["raw_payload"]["screen"] == "1536x864"


def test_external_transaction_has_a_savepoint_around_best_effort_capture(monkeypatch):
    from core.storage.accounts import device_snapshots

    events = []
    class Savepoint:
        def __enter__(self):
            events.append("savepoint")
        def __exit__(self, kind, error, traceback):
            events.append("rollback" if kind else "release")

    connection = Mock(transaction=lambda: Savepoint())
    def fail(*args, **kwargs):
        events.append("write")
        raise RuntimeError("fixture")
    monkeypatch.setattr(device_snapshots, "save_snapshot", fail)
    result = device_capture.persist_captured_snapshot(
        7, "fixture@example.test", {"raw_payload": {"screen": "1536x864"}}, conn=connection,
    )
    assert result["ok"] is False
    assert events == ["savepoint", "write", "rollback"]


def test_persistence_contract_error_keeps_safe_specific_cause(monkeypatch):
    from core.storage.accounts import device_snapshots

    def conflict(*args, **kwargs):
        raise device_snapshots.DeviceSnapshotConflict("device_snapshot_registration_conflict")
    monkeypatch.setattr(device_snapshots, "save_snapshot", conflict)
    result = device_capture.persist_captured_snapshot(
        7, "fixture@example.test", {"raw_payload": {"screen": "1536x864"}},
    )
    assert result["cause_code"] == "device_snapshot_registration_conflict"
