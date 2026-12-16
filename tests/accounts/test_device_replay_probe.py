"""严格重放的来源、HTTP 和 VM 观测比较。"""
from copy import deepcopy

import pytest

from tests.accounts._device_replay_test_support import (
    _snapshot, _source_vm_build, _source_vm_environment,
)


def test_probe_compares_actual_upstream_vm_with_all_saved_vm_fields(monkeypatch):
    from core.accounts.device_replay import probe_snapshot
    from core.accounts.device_replay import session as replay_session

    snapshot = _snapshot()
    source_environment = snapshot["vm_observation"]["observations"][0]["environment"]
    source_environment["navigator"].update(platform="MacIntel", vendor="Apple Computer, Inc.")
    source_environment["screen"].update(width=1728, height=1117)
    source_environment["webgl"].update(vendor="Apple Inc.", renderer="Apple GPU")
    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    report = probe_snapshot(
        {"email": "replay@example.test", "registration_driver": "protocol_oss_2"}, snapshot,
    )
    assert report["vm"]["observed"] is True
    paths = {item["field"] for item in report["differences"]}
    assert {
        "vm.observations[0].navigator.platform", "vm.observations[0].navigator.vendor",
        "vm.observations[0].screen.width", "vm.observations[0].screen.height",
        "vm.observations[0].webgl.vendor", "vm.observations[0].webgl.renderer",
    } <= paths
    assert report["tls"]["verified"] is False
    assert report["strict_replay_verified"] is False
    assert "http.live_observation" in report["missing"]


def test_probe_does_not_promote_unobserved_headers_to_not_sent(monkeypatch):
    from core.accounts.device_replay import probe_snapshot
    from core.accounts.device_replay import session as replay_session

    snapshot = _snapshot()
    snapshot["http_observation"] = {"status": "partial", "requests": [{
        "host": "auth.openai.com", "request_category": "password_verify", "method": "POST",
        "headers": {"sec-ch-ua-arch": {"state": "not_observed"}},
    }]}
    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    report = probe_snapshot(
        {"email": "replay@example.test", "registration_driver": "protocol_oss_2"},
        snapshot, live_http={"status": "partial", "requests": [{
            "host": "auth.openai.com", "request_category": "password_verify", "method": "POST",
            "headers": {"sec-ch-ua-arch": {"state": "not_observed"}},
        }]},
    )
    assert "http.requests[0].headers.sec-ch-ua-arch" in report["missing"]
    assert report["http"]["wire_verified"] is False
    assert report["strict_replay_verified"] is False


def test_probe_reports_matching_observed_layers_without_claiming_full_tls(monkeypatch):
    from core.accounts.device_replay import probe_snapshot
    from core.accounts.device_replay import session as replay_session
    from core.accounts.device_replay.probe import observe_replayed_vm

    snapshot = _snapshot()
    account = {"email": "replay@example.test", "registration_driver": "protocol_oss_2"}
    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    session = replay_session.open_replayed_session(account, snapshot, "")
    try:
        actual_vm = observe_replayed_vm(session)
    finally:
        session.close()
    # Explicit loaded-SDK fixture; the actual offline action itself never
    # provides this evidence and is rejected by the dedicated eligibility tests.
    actual_vm["vm_build"]["sdk_sha256"] = "b" * 64
    snapshot["vm_observation"] = {"status": "observed", "observations": [{
        "action": "requirements", "environment": actual_vm["vm_observation"],
        "build": actual_vm["vm_build"],
    }]}
    http = {"status": "partial", "scope": "transport_dispatch_explicit_headers",
            "native_defaults_not_observed": True, "requests": [{
                "host": "auth.openai.com", "request_category": "password_verify", "method": "POST",
                "headers": {"user-agent": {"state": "sent_value", "value": "saved-ua"}},
            }]}
    snapshot["http_observation"] = http
    report = probe_snapshot(account, snapshot, live_http=http, live_vm=actual_vm)
    assert report["configuration"]["matches"] is True
    assert report["http"]["explicit_headers_match"] is True
    assert report["vm"]["matches"] is True
    assert report["source_replay_verified"] is True
    assert report["contract_matches"] is True
    assert report["http"]["wire_verified"] is False
    assert report["tls"]["verified"] is False
    assert report["strict_replay_verified"] is False


def test_probe_with_existing_session_still_validates_account_binding(monkeypatch):
    from core.accounts.device_replay import probe_snapshot
    from core.accounts.device_replay import session as replay_session

    snapshot = _snapshot()
    account = {"email": "replay@example.test", "registration_driver": "protocol_oss_2"}
    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    session = replay_session.open_replayed_session(account, snapshot, "")
    try:
        report = probe_snapshot(
            {"email": "other@example.test", "registration_driver": "protocol_oss_2"},
            snapshot, session=session,
        )
        assert report["configuration"]["matches"] is False
        assert report["error"] == "device_replay_snapshot_ineligible"
    finally:
        session.close()


def test_probe_prefers_observation_from_same_sdk_session(monkeypatch):
    from core.accounts.device_replay import probe_snapshot
    from core.accounts.device_replay import session as replay_session
    from core.accounts.device_replay import probe as replay_probe

    snapshot = _snapshot()
    account = {"email": "replay@example.test", "registration_driver": "protocol_oss_2"}
    environment = _source_vm_environment()
    build = _source_vm_build()
    snapshot["vm_observation"] = {"status": "observed", "observations": [{
        "action": "solve", "environment": environment, "build": build,
    }]}
    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    session = replay_session.open_replayed_session(account, snapshot, "")
    session.device_capture.observe_vm(environment, action="solve", build=build)
    monkeypatch.setattr(replay_probe, "observe_replayed_vm",
                        lambda *_a: pytest.fail("must use the observed SDK instance"))
    try:
        report = probe_snapshot(account, snapshot, session=session)
        assert report["vm"]["matches"] is True
        assert report["vm"]["comparison_complete"] is True
        assert report["vm"]["build"]["sdk_sha256"] == "b" * 64
    finally:
        session.close()


def test_probe_missing_known_http_scope_cannot_verify_whole_source(monkeypatch):
    from core.accounts.device_replay import probe_snapshot
    from core.accounts.device_replay import session as replay_session
    from core.accounts.device_replay.probe import observe_replayed_vm

    snapshot = _snapshot()
    account = {"email": "replay@example.test", "registration_driver": "protocol_oss_2"}
    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    session = replay_session.open_replayed_session(account, snapshot, "")
    try:
        actual_vm = observe_replayed_vm(session)
    finally:
        session.close()
    actual_vm["vm_build"]["sdk_sha256"] = "b" * 64
    snapshot["vm_observation"] = {"status": "observed", "observations": [{
        "action": "requirements", "environment": actual_vm["vm_observation"],
        "build": actual_vm["vm_build"],
    }]}
    known = {"host": "auth.openai.com", "request_category": "password_verify", "method": "POST",
             "headers": {"user-agent": {"state": "sent_value", "value": "saved-ua"}}}
    omitted = {"host": "sentinel.openai.com", "request_category": "sentinel_challenge", "method": "POST",
               "headers": {"accept-language": {"state": "sent_value", "value": "en-US"}}}
    snapshot["http_observation"] = {"requests": [known, omitted]}
    report = probe_snapshot(account, snapshot, live_http={"requests": [known]}, live_vm=actual_vm)
    assert report["http"]["explicit_headers_match"] is True
    assert report["http"]["comparison_complete"] is False
    assert report["contract_matches"] is False
    assert report["source_replay_verified"] is False
