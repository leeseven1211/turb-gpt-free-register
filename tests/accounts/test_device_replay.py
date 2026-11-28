"""Strict replay must never invent provenance or silently change transport."""
from copy import deepcopy

import pytest


def _source_vm_environment():
    return {
        "observation_status": "observed",
        "navigator": {
            "userAgent": "Mozilla/5.0 Chrome/152.0.0.0", "platform": "Win32", "vendor": "Google Inc.",
            "language": "en-US", "languages": ["en-US", "en"], "hardwareConcurrency": 12,
            "deviceMemory": {"state": "value", "value": 8}, "maxTouchPoints": 0,
        },
        "screen": {"width": 1536, "height": 864, "availWidth": 1536, "availHeight": 864,
                   "colorDepth": 24, "pixelDepth": 24},
        "window": {"innerWidth": 1536, "innerHeight": 864, "outerWidth": 1536,
                   "outerHeight": 944, "devicePixelRatio": 1.25},
        "webgl": {"vendor": "Google Inc. (Intel)", "renderer": "Intel D3D11"},
        "timezone": {"name": "America/New_York", "offset_minutes": 240},
    }


def _source_vm_build():
    return {"script_sha256": "a" * 64, "sdk_sha256": "b" * 64}


def _snapshot():
    return {
        "capture_kind": "registration",
        "operation": "registration",
        "email": "replay@example.test",
        "registration_driver": "protocol_oss_2",
        "profile_driver": "protocol_oss_2",
        "profile_source": "upstream_registration",
        "kernel_build": {
            "schema_version": 1,
            "implementation": "protocol_oss_2",
            "sources": {"upstream.py": "a" * 64},
            "dependencies": {"wreq": "0.13.0"},
            "manifest_sha256": "b" * 64,
        },
        "generator_version": "sha256:" + "a" * 64,
        "device_id": "registration-device",
        "emulation": "Profile.Chrome152",
        "raw_payload": {
            "impersonate": "chrome152",
            "user_agent": "Mozilla/5.0 Chrome/152.0.0.0",
            "lang": "en-US",
            "lang_full": "en-US,en;q=0.9",
            "screen": "1536x864",
            "browser_type": "chrome",
            "platform": "Win32",
            "vendor": "Google Inc.",
            "hardware_concurrency": 12,
            "device_memory": 8,
            "device_pixel_ratio": 1.25,
            "max_touch_points": 0,
            "timezone": "America/New_York",
            "sec_ch_ua": '"Chromium";v="152"',
            "sec_ch_ua_mobile": "?0",
            "sec_ch_ua_platform": '"Windows"',
            "sec_ch_ua_arch": "",
            "ua_arch": '"x86"',
        },
        "http_observation": {"status": "partial", "requests": []},
        "vm_observation": {"status": "observed", "observations": [{
            "action": "requirements", "environment": _source_vm_environment(), "build": _source_vm_build(),
        }]},
    }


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


def test_real_replay_preflight_and_auth_navigation_keep_native_redirect_context(monkeypatch):
    """保留真实会话和预检 helper，仅替换外部网络派发。"""
    import json
    from types import SimpleNamespace
    from urllib.parse import parse_qs, urlsplit

    import wreq

    from core.accounts.device_replay import session as replay_session
    from core.accounts.liveness.protocol import legacy
    from core.accounts.password_setup.reset_support import PasswordResetAuthPageSession
    from core.kernels.protocol.protocol_oss_2.upstream.http_client_wreq import WreqSession

    snapshot = _snapshot()
    original = deepcopy(snapshot)
    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    monkeypatch.setattr(legacy, "human_delay", lambda *_args: None)
    calls = []

    class RawResponse:
        def __init__(self, url, payload, *, history=()):
            self.url = url
            self.status = SimpleNamespace(as_int=lambda: 200)
            self.headers = wreq.HeaderMap({})
            self.cookies = []
            self.history = list(history)
            self.body = json.dumps(payload)

        def text(self):
            return self.body

        def bytes(self):
            return self.body.encode()

        def raise_for_status(self):
            pass

        def close(self):
            pass

    class OfflineClient:
        def __init__(self, jar):
            self.cookie_jar = jar

        def get(self, url, **kwargs):
            calls.append(("GET", url))
            parsed = urlsplit(url)
            if parsed.hostname == "auth.openai.com" and parsed.query:
                # WreqResponse.history 原样暴露原生 History 的字段。
                # 原生 HeaderMap 没有 items()，键值对都是 memoryview。
                history = [
                    SimpleNamespace(
                        url="https://auth.openai.com/api/accounts/authorize",
                        headers=wreq.HeaderMap({"Location": "/log-in?auth_page=first"}),
                    ),
                    SimpleNamespace(
                        url="https://auth.openai.com/log-in?auth_page=first",
                        headers=wreq.HeaderMap({"Location": "/log-in/password?auth_page=selected"}),
                    ),
                    SimpleNamespace(
                        url="https://evil.example.test/redirect",
                        headers=wreq.HeaderMap({"Location": "https://auth.openai.com/log-in?auth_page=external"}),
                    ),
                ]
                if parsed.path == "/reset-password":
                    assert parse_qs(parsed.query)["auth_page"] == ["selected"]
                    history = [SimpleNamespace(
                        url=url, headers=wreq.HeaderMap({
                            "Location": "/reset-password?auth_page=reset-page",
                        }),
                    )]
                    return RawResponse("https://auth.openai.com/reset-password", {}, history=history)
                return RawResponse("https://auth.openai.com/log-in/password", {}, history=history)
            payload = {"csrfToken": "offline-csrf"} if parsed.path == "/api/auth/csrf" else {}
            return RawResponse(url, payload)

        def post(self, url, **kwargs):
            calls.append(("POST", url))
            assert urlsplit(url).path == "/api/auth/signin/openai"
            assert "csrfToken=offline-csrf" in kwargs["body"]
            return RawResponse(url, {
                "url": "https://auth.openai.com/api/accounts/authorize?state=offline",
            })

        def close(self):
            pass

    real_init = WreqSession.__init__

    def offline_init(self, *args, **kwargs):
        real_init(self, *args, **kwargs)
        native, jar = self._client, self._jar()
        native.close()
        self._client = OfflineClient(jar)

    monkeypatch.setattr(WreqSession, "__init__", offline_init)
    session, authorize = replay_session.preflight_replayed_session(
        "replay@example.test", "", snapshot,
        account={"email": "replay@example.test", "registration_driver": "protocol_oss_2"},
    )
    try:
        page = PasswordResetAuthPageSession(session)
        page.get(authorize, allow_redirects=True)
        assert page.get_auth_headers()["OpenAI-Auth-Page"] == "selected"
        page.get("https://auth.openai.com/reset-password", allow_redirects=True)
        assert page.get_auth_headers()["OpenAI-Auth-Page"] == "reset-page"
        assert isinstance(session.session, WreqSession)
        assert snapshot == original
        assert [urlsplit(url).path for method, url in calls if method == "POST"] == [
            "/api/auth/signin/openai",
        ]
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


def test_existing_sentinel_helpers_use_only_opt_in_upstream_bundle():
    from core.auth.protocol.openai_auth import build_sentinel_header, request_sentinel_token

    class StrictSession:
        def request_reset_sentinel(self, flow):
            assert flow == "password_verify"
            return "upstream-sdk-token", "upstream-so-token"

    session = StrictSession()
    bundle = request_sentinel_token(session, "password_verify")
    assert build_sentinel_header(session, bundle, "password_verify") == (
        "upstream-sdk-token", "upstream-so-token",
    )
    with pytest.raises(ValueError, match="replayed_sentinel_flow_mismatch"):
        build_sentinel_header(session, bundle, "password_reset")


def test_candidate_authentication_requires_a_real_password_step(monkeypatch):
    from core.accounts.device_replay import DeviceReplayError, authenticate_replayed_password
    from core.accounts.device_replay import session as replay_session
    from core.accounts.device_replay import authentication as replay_auth
    from core.accounts.liveness.protocol import v3

    snapshot = _snapshot()
    account = {"email": "replay@example.test", "registration_driver": "protocol_oss_2"}
    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    session = replay_session.open_replayed_session(account, snapshot, "")
    monkeypatch.setattr(
        replay_auth, "preflight_replayed_session",
        lambda *_a, **_k: (session, "https://chatgpt.com/"),
    )
    monkeypatch.setattr(
        v3, "_authenticate", lambda *_a, **_k: (
            {"accessToken": "old-cookie-token", "user": {"email": "replay@example.test"},
             "account": {}}, ["existing_session"],
        ),
    )
    with pytest.raises(DeviceReplayError) as caught:
        authenticate_replayed_password(
            "replay@example.test", "new-password", account=account, snapshot=snapshot, proxy="",
        )
    assert caught.value.code == "device_replay_password_not_submitted"


def test_candidate_authentication_sends_password_on_same_wreq_session(monkeypatch):
    import json
    from types import SimpleNamespace

    from core.accounts.device_replay import authenticate_replayed_password
    from core.accounts.device_replay import session as replay_session
    from core.accounts.device_replay import authentication as replay_auth
    from core.kernels.protocol.protocol_oss_2.upstream import sentinel_quickjs

    snapshot = _snapshot()
    snapshot["id"] = 710
    snapshot["digest"] = "d" * 64
    snapshot["binding"] = {"account_id": 81, "normalized_email": "replay@example.test"}
    account = {"id": 81, "email": "replay@example.test", "registration_driver": "protocol_oss_2"}
    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    session = replay_session.open_replayed_session(account, snapshot, "")
    native = session.session
    info = {"accessToken": "fresh-candidate-token", "user": {
        "email": "replay@example.test", "id": "user-replay",
    }, "account": {"id": "workspace-replay"}}
    sent = []

    def get_response(url, **_kwargs):
        return SimpleNamespace(status_code=200, url=url, headers={}, text="",
                               json=lambda: info if url.endswith("/api/auth/session") else {})

    def post_response(url, **kwargs):
        sent.append((url, kwargs))
        return SimpleNamespace(
            status_code=200, url=url, headers={}, text="",
            json=lambda: {"continue_url": "https://chatgpt.com/"},
        )

    monkeypatch.setattr(native, "get", get_response)
    monkeypatch.setattr(native, "post", post_response)
    monkeypatch.setattr(
        replay_auth, "preflight_replayed_session",
        lambda *_a, **_k: (session, "https://auth.openai.com/log-in/password"),
    )
    monkeypatch.setattr(sentinel_quickjs, "get_sentinel_token_via_quickjs",
                        lambda *_a, **_k: ("actual-upstream-vm-token", ""))
    result = authenticate_replayed_password(
        "replay@example.test", "new-candidate-password",
        account=account, snapshot=snapshot, proxy="",
    )
    assert result["ok"] is True
    assert result["password_auth_status"] == "verified"
    assert result["access_token"] == "fresh-candidate-token"
    assert result["_protocol_session"]["device_id"] == "registration-device"
    assert result["_protocol_session"]["browser_profile"] == snapshot["raw_payload"]
    assert result["_protocol_session"]["_registration_replay"]["registration_snapshot_id"] == 710
    assert result["_protocol_session"]["_registration_replay"]["snapshot_digest"] == "d" * 64
    assert result["_protocol_session"]["_registration_replay"]["binding"] == snapshot["binding"]
    assert result["_protocol_session"]["_registration_replay"]["kernel_build"] == snapshot["kernel_build"]
    assert result["_device_operation_snapshot"]["operation"] == "password_verify"
    assert sent[0][0] == "https://auth.openai.com/api/accounts/password/verify"
    assert json.loads(sent[0][1]["data"]) == {"password": "new-candidate-password"}
    assert sent[0][1]["headers"]["openai-sentinel-token"] == "actual-upstream-vm-token"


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


def test_preflight_cancellation_closes_original_transport(monkeypatch):
    from core.accounts.device_replay import session as replay_session
    from core.accounts.liveness.protocol import legacy

    snapshot = _snapshot()
    account = {"email": "replay@example.test", "registration_driver": "protocol_oss_2"}
    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    current = replay_session.open_replayed_session(account, snapshot, "")
    closed = []
    monkeypatch.setattr(current.session, "close", lambda: closed.append(True))
    monkeypatch.setattr(replay_session, "open_replayed_session", lambda *_a, **_k: current)
    monkeypatch.setattr(legacy, "_warm_protocol_login_context",
                        lambda *_a: (_ for _ in ()).throw(KeyboardInterrupt()))
    with pytest.raises(KeyboardInterrupt):
        replay_session.preflight_replayed_session(
            "replay@example.test", "", snapshot, account=account,
        )
    assert closed == [True]


def test_preflight_failure_attaches_actual_capture_without_replacing_error(monkeypatch):
    from core.accounts.device_replay import session as replay_session
    from core.accounts.liveness.protocol import legacy
    from core.operations.task_gateway import OperationLeaseLost

    snapshot = _snapshot()
    account = {"email": "replay@example.test", "registration_driver": "protocol_oss_2"}
    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    session = replay_session.open_replayed_session(account, snapshot, "")
    session.device_capture.observe_http(
        "GET", "https://chatgpt.com/", {"user-agent": "actual-dispatch-ua"},
        emulation="Profile.Chrome152",
    )
    original = OperationLeaseLost("preflight_lease_lost")
    monkeypatch.setattr(replay_session, "open_replayed_session", lambda *_a, **_k: session)
    monkeypatch.setattr(legacy, "_warm_protocol_login_context",
                        lambda *_a: (_ for _ in ()).throw(original))
    with pytest.raises(OperationLeaseLost) as caught:
        replay_session.preflight_replayed_session(
            "replay@example.test", "", snapshot, account=account,
        )
    assert caught.value is original
    assert caught.value._device_operation_snapshot["http_observation"]["requests"][0]["headers"][
        "user-agent"] == {"state": "sent_value", "value": "actual-dispatch-ua"}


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


@pytest.mark.parametrize("code,rejected", [
    ("password_rejected", True),
    ("password_reset_required", True),
    ("password_result_unknown", False),
    ("mfa_rejected", False),
])
def test_candidate_auth_failure_keeps_structured_recovery_evidence(monkeypatch, code, rejected):
    from core.accounts.device_replay import authenticate_replayed_password
    from core.accounts.device_replay import authentication as replay_auth
    from core.accounts.liveness.protocol import v3
    from core.accounts.liveness.protocol.v2 import ProtocolV2AuthError
    from core.accounts.password_setup.reset import _candidate_explicitly_rejected

    class Session:
        def close(self):
            self.closed = True

    session = Session()
    error = ProtocolV2AuthError(code, response_observed=True)
    error.diagnostics = {"operation": "password_verify", "http_status": 401}
    error.mutation_submitted = True
    error.action_dispatched = True
    monkeypatch.setattr(replay_auth, "preflight_replayed_session",
                        lambda *_a, **_k: (session, "https://auth.openai.com/log-in/password"))
    monkeypatch.setattr(v3, "_authenticate", lambda *_a, **_k: (_ for _ in ()).throw(error))
    result = authenticate_replayed_password(
        "replay@example.test", "candidate-password",
        account={"email": "replay@example.test"}, snapshot={}, proxy="",
    )
    assert result["ok"] is False
    assert result["error"] == code
    assert result["auth_diagnostics"] == {"operation": "password_verify", "http_status": 401}
    assert result["mutation_submitted"] is True
    assert result["remote_response_received"] is True
    assert _candidate_explicitly_rejected(result) is rejected
    assert session.closed is True


@pytest.mark.parametrize("control", ["cancel", "lease"])
def test_wrapped_control_error_preserves_original_type(monkeypatch, control):
    from types import SimpleNamespace
    from core.accounts.device_replay import authenticate_replayed_password
    from core.accounts.device_replay import authentication as replay_auth
    from core.accounts.liveness.protocol import v3
    from core.accounts.liveness.protocol.v2 import ProtocolV2AuthError
    from core.auth.state_machine import CancellationRequested
    from core.operations.task_gateway import OperationLeaseLost

    original = CancellationRequested("cancel") if control == "cancel" else OperationLeaseLost("lost")
    wrapped = ProtocolV2AuthError("password_sentinel_failed")
    wrapped.__cause__ = original
    monkeypatch.setattr(replay_auth, "preflight_replayed_session",
                        lambda *_a, **_k: (SimpleNamespace(close=lambda: None), "authorize"))
    monkeypatch.setattr(v3, "_authenticate", lambda *_a, **_k: (_ for _ in ()).throw(wrapped))
    with pytest.raises(type(original)) as caught:
        authenticate_replayed_password(
            "replay@example.test", "candidate-password",
            account={"email": "replay@example.test"}, snapshot={}, proxy="",
        )
    assert caught.value is original


def test_upstream_catch_all_cannot_swallow_checkpoint_lease_loss(monkeypatch, tmp_path):
    from core.accounts.device_replay import open_replayed_session
    from core.accounts.device_replay import session as replay_session
    from core.kernels.protocol.protocol_oss_2.upstream import sentinel_quickjs as upstream
    from core.operations.task_gateway import OperationLeaseLost

    snapshot = _snapshot()
    account = {"email": "replay@example.test", "registration_driver": "protocol_oss_2"}
    original = OperationLeaseLost("lease_lost_during_challenge")
    checks = []

    def checkpoint():
        checks.append(True)
        if len(checks) == 2:
            raise original

    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    monkeypatch.setattr(upstream, "_ensure_sdk_file", lambda *_a: tmp_path / "sdk.js")
    monkeypatch.setattr(upstream, "_run_quickjs_action", lambda **_k: {"request_p": "proof"})
    session = open_replayed_session(account, snapshot, "", checkpoint=checkpoint)
    try:
        with pytest.raises(OperationLeaseLost) as caught:
            session.request_reset_sentinel("password_verify")
        assert caught.value is original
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


def test_strict_response_rejects_server_device_cookie_rotation(monkeypatch):
    from types import SimpleNamespace
    from core.accounts.device_replay import DeviceReplayError, open_replayed_session
    from core.accounts.device_replay import session as replay_session

    snapshot = _snapshot()
    account = {"email": "replay@example.test", "registration_driver": "protocol_oss_2"}
    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    session = open_replayed_session(account, snapshot, "")

    def response(url, **_kw):
        session.session.cookies.set("oai-did", "server-rotated-device", domain="auth.openai.com")
        return SimpleNamespace(status_code=200, url=url, headers={})

    monkeypatch.setattr(session.session, "get", response)
    try:
        with pytest.raises(DeviceReplayError) as caught:
            session.get("https://auth.openai.com/log-in/password", headers={})
        assert caught.value.code == "device_replay_device_cookie_mismatch"
        assert caught.value.detail["phase"] == "response"
        assert session.device_id == "registration-device"
        assert snapshot["device_id"] == "registration-device"
    finally:
        session.close()


def test_foreign_device_cookie_does_not_override_native_trusted_domain_check(monkeypatch):
    from types import SimpleNamespace
    from core.accounts.device_replay import open_replayed_session
    from core.accounts.device_replay import session as replay_session

    snapshot = _snapshot()
    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    session = open_replayed_session(
        {"email": "replay@example.test", "registration_driver": "protocol_oss_2"}, snapshot, "",
    )
    # The compatibility mirror is flattened by name. The native domain jar must
    # remain authoritative when another domain has an unrelated oai-did.
    session.session.cookies.set("oai-did", "foreign-device", domain="foreign.test")
    monkeypatch.setattr(session.session, "get", lambda url, **_k: SimpleNamespace(
        status_code=200, url=url, headers={},
    ))
    try:
        assert session.get("https://auth.openai.com/log-in/password", headers={}).status_code == 200
    finally:
        session.close()


def test_device_cookie_conflict_blocks_final_password_post_before_dispatch(monkeypatch):
    from core.accounts.device_replay import DeviceReplayError, open_replayed_session
    from core.accounts.device_replay import session as replay_session

    snapshot = _snapshot()
    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    session = open_replayed_session(
        {"email": "replay@example.test", "registration_driver": "protocol_oss_2"}, snapshot, "",
    )
    session.session.cookies.set("oai-did", "different-device", domain="chatgpt.com")
    sent = []
    monkeypatch.setattr(session.session, "post", lambda *_a, **_k: sent.append(True))
    try:
        with pytest.raises(DeviceReplayError) as caught:
            session.post("https://auth.openai.com/api/accounts/password/reset", data="{}")
        assert caught.value.code == "device_replay_device_cookie_mismatch"
        assert caught.value.detail["phase"] == "before_request"
        assert caught.value.mutation_submitted is False
        assert sent == []
    finally:
        session.close()
