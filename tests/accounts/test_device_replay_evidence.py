"""Source VM evidence must come from an actual captured challenge environment."""
from copy import deepcopy
from unittest.mock import patch

import pytest

from core.accounts.password_setup import replay
from tests.accounts.test_device_replay import _snapshot


ACCOUNT = {"id": 81, "email": "replay@example.test", "registration_driver": "protocol_oss_2"}


def _bound_snapshot():
    snapshot = _snapshot()
    snapshot.update(id=711, digest="d" * 64, binding={
        "account_id": 81, "normalized_email": "replay@example.test",
    })
    return snapshot


@pytest.mark.parametrize("vm", [
    {"status": "not_observed", "observations": []},
    {"status": "observed"},
    {"status": "observed", "observations": []},
    {"status": "observed", "observations": [{
        "action": "requirements", "environment": {"observation_status": "failed"},
        "build": {"script_sha256": "a" * 64, "sdk_sha256": "b" * 64},
    }]},
    {"status": "observed", "observations": [{
        "action": "requirements", "environment": {}, "build": {},
    }]},
])
def test_unobserved_source_vm_cannot_enter_explicit_strict_execution(vm):
    from core.accounts.device_replay import validate_registration_snapshot

    snapshot = _bound_snapshot()
    snapshot["vm_observation"] = vm
    validation = validate_registration_snapshot(ACCOUNT, snapshot, snapshot["kernel_build"])
    assert validation.ok is False
    assert any(field.startswith("vm_observation") for field in validation.missing)
    with patch.object(replay.device_snapshots, "load_registration_snapshot", return_value=snapshot):
        with pytest.raises(replay.ReplaySelectionError) as caught:
            replay.select_replay_context(ACCOUNT, mode="strict")
    assert caught.value.code.startswith("registration_vm_")
    assert caught.value.detail["missing"]


def test_offline_source_probe_cannot_be_promoted_to_a_registered_challenge():
    from core.accounts.device_replay import validate_registration_snapshot

    snapshot = _bound_snapshot()
    snapshot["vm_observation"]["observations"][0]["action"] = "device_snapshot"
    validation = validate_registration_snapshot(ACCOUNT, snapshot, snapshot["kernel_build"])
    assert validation.ok is False
    with patch.object(replay.device_snapshots, "load_registration_snapshot", return_value=snapshot):
        selected = replay.select_replay_context(ACCOUNT, mode="auto")
    assert selected["status"] == "unavailable"
    assert selected["snapshot"] is None
    assert selected["reason"] == "registration_vm_source_scope_unavailable"


def test_auto_keeps_safe_source_presence_and_missing_facts_without_executable_snapshot():
    snapshot = _bound_snapshot()
    snapshot["vm_observation"] = {"status": "not_observed", "observations": []}
    snapshot["raw_payload"]["user_agent"] = "private-source-device-value"
    with patch.object(replay.device_snapshots, "load_registration_snapshot", return_value=snapshot):
        selected = replay.select_replay_context(ACCOUNT, mode="auto")
    public = replay.public_replay_result(selected)
    assert selected["snapshot"] is None
    assert selected["driver"] == ""
    assert replay.recovery_provenance(selected) is None
    assert public["replay_status"] == "unavailable"
    assert public["replay_snapshot_id"] == 711
    assert public["replay_evidence"]["registration_snapshot_present"] is True
    assert public["replay_evidence"]["source_kernel_bound"] is False
    assert public["replay_evidence"]["source_vm_observed"] is False
    assert public["replay_evidence"]["source_vm_unobserved"] == ["vm_observation.status"]
    assert "private-source-device-value" not in repr(selected)
    assert "private-source-device-value" not in repr(public)


def test_missing_core_namespace_is_rejected_even_if_status_claims_observed():
    from core.accounts.device_replay import validate_registration_snapshot

    snapshot = _bound_snapshot()
    del snapshot["vm_observation"]["observations"][0]["environment"]["window"]
    validation = validate_registration_snapshot(ACCOUNT, snapshot, snapshot["kernel_build"])
    assert validation.ok is False
    assert any(".window." in field for field in validation.missing)


@pytest.mark.parametrize("field", ["sdk_sha256", "script_sha256"])
def test_python_actual_source_build_identity_cannot_be_replaced_by_status(field):
    from core.accounts.device_evidence import source_vm_evidence

    snapshot = _bound_snapshot()
    del snapshot["vm_observation"]["observations"][0]["build"][field]
    evidence = source_vm_evidence(snapshot)
    assert evidence["eligible"] is False
    assert f"vm_observation.observations[0].build.{field}" in evidence["missing"]


def test_python_partial_timezone_preserves_actual_other_fields():
    from core.accounts.device_evidence import source_vm_evidence

    snapshot = _bound_snapshot()
    snapshot["vm_observation"]["status"] = "partial"
    environment = snapshot["vm_observation"]["observations"][0]["environment"]
    environment["observation_status"] = "partial"
    environment["timezone"] = {"name": None, "offset_minutes": None}
    before = deepcopy(snapshot)
    evidence = source_vm_evidence(snapshot)
    assert evidence["eligible"] is True
    assert evidence["unobserved"] == [
        "vm_observation.observations[0].environment.timezone.name",
        "vm_observation.observations[0].environment.timezone.offset_minutes",
    ]
    assert snapshot == before


def test_native_real_challenge_partial_timezone_is_eligible_without_inventing_timezone():
    from core.accounts.device_evidence import source_vm_evidence

    snapshot = _bound_snapshot()
    environment = deepcopy(snapshot["vm_observation"]["observations"][0]["environment"])
    memory = environment["navigator"]["deviceMemory"]
    environment["navigator"]["deviceMemory"] = memory["value"]
    environment.update(
        observation_scope="sentinel_vm_device_allowlist",
        observation_status="partial", execution_status="challenge_executed",
        timezone_iana=None, timezone_status="unavailable",
        webgl_vendor=environment["webgl"]["vendor"], webgl_renderer=environment["webgl"]["renderer"],
    )
    environment.pop("webgl")
    environment.pop("timezone")
    snapshot.update(registration_driver="sentinel_rs", profile_driver="sentinel_rs",
                    profile_source="runtime", vm_observation=environment)
    before = deepcopy(snapshot)
    result = source_vm_evidence(snapshot)
    assert result["eligible"] is True
    assert result["unobserved"] == ["vm_observation.timezone_iana"]
    assert snapshot == before
    account = {**ACCOUNT, "registration_driver": "sentinel_rs"}
    with patch.object(replay.device_snapshots, "load_registration_snapshot", return_value=snapshot):
        assert replay.select_replay_context(account, mode="strict")["status"] == "source_bound"
    for scope in ("configured_vm_not_challenge_execution", "created_for_challenge"):
        snapshot["vm_observation"]["execution_status"] = scope
        assert source_vm_evidence(snapshot)["eligible"] is False


def test_unobserved_http_stays_unknown_without_blocking_real_source_vm_execution():
    snapshot = _bound_snapshot()
    snapshot["http_observation"] = {"status": "not_observed", "requests": []}
    with patch.object(replay.device_snapshots, "load_registration_snapshot", return_value=snapshot):
        selected = replay.select_replay_context(ACCOUNT, mode="strict")
    public = replay.public_replay_result(selected)["replay_evidence"]
    assert selected["status"] == "source_bound"
    assert public["source_vm_observed"] is True
    assert public["source_http_explicit_headers_observed"] is False
    assert public["source_vm_match_verified"] is False
    assert public["source_http_match_verified"] is False
    assert public["full_tls_equivalence_verified"] is False


@pytest.mark.parametrize("field,value", [
    ("status", []), ("status", {}), ("action", []), ("action", {}),
])
def test_malformed_vm_status_or_scope_returns_missing_instead_of_type_error(field, value):
    from core.accounts.device_evidence import source_vm_evidence

    snapshot = _bound_snapshot()
    if field == "status":
        snapshot["vm_observation"]["status"] = value
    else:
        snapshot["vm_observation"]["observations"][0]["action"] = value
    evidence = source_vm_evidence(snapshot)
    assert evidence["eligible"] is False
    assert evidence["missing"]


@pytest.mark.parametrize("scope,headers,observed", [
    ("transport_dispatch_explicit_headers", {"user-agent": {"state": "sent_value"}}, False),
    ("transport_dispatch_explicit_headers", {"user-agent": {"state": "sent_value", "value": ""}}, False),
    ("transport_dispatch_explicit_headers", {"cookie": {"state": "sent_value", "value": "private"}}, False),
    ("not_observed", {"user-agent": {"state": "sent_value", "value": "ua"}}, False),
    ("transport_dispatch_explicit_headers", {"user-agent": {"state": "sent_value", "value": "ua"}}, True),
    ("transport_dispatch_effective_device_headers", {"sec-ch-ua-model": {"state": "sent_empty", "value": ""}}, True),
])
def test_http_public_observation_requires_actual_device_header_state(scope, headers, observed):
    from core.accounts.device_evidence import source_http_observed

    snapshot = _bound_snapshot()
    snapshot["http_observation"] = {"status": "partial", "scope": scope, "requests": [{
        "host": "auth.openai.com", "method": "POST", "headers": headers,
    }]}
    assert source_http_observed(snapshot) is observed
