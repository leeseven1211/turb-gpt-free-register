"""普通 Rust 刷新必须带同一槽位的完整 native 指纹。"""
from copy import deepcopy
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

import pytest

from core.kernels.rust.sentinel_rs import bridge, run_refresh_at
from core.kernels.rust import sentinel_rs
from tests.rust.refresh_profile_fixtures import RAW, saved_profile, snapshot


def invoke(*, slot="secondary_rust", selected=None, sources=None, cached=None, source_error=None,
           reuse_session=True, session_reused=False):
    selected = selected if selected is not None else saved_profile()
    route = {"slot": slot, "device_id": selected["device_id"], "profile": selected}
    payload = {
        "ok": True, "access_token": "fixture-at", "device_id": "rust-device",
        "session": {"user": {"id": "u"}, "account": {"id": "a"}},
        "session_reused": session_reused,
    }
    with ExitStack() as stack:
        for name, value in (
            ("core.storage.accounts.get_account", {"id": 17}),
            ("core.accounts.credentials.get_account_login_credentials", ("fixture-password", "")),
            ("core.storage.accounts.protocol_sessions.load_session", cached or {}),
            ("core.storage.accounts.protocol_sessions.save_session", True),
            ("core.storage.accounts.device_profiles.load_profile", selected),
            ("core.accounts.device_profile_service.resolve_account_device_identity", route),
            ("core.storage.accounts.device_profiles.touch_last_used", None),
        ):
            stack.enter_context(patch(name, return_value=value))
        stack.enter_context(patch(
            "core.storage.accounts.device_snapshots.list_rust_profile_sources",
            return_value=sources if sources is not None else [snapshot()], side_effect=source_error, create=True,
        ))
        stack.enter_context(patch.object(bridge, "resolve_refresh_binary", return_value=Path("/fixture/refresh")))
        run = stack.enter_context(patch.object(bridge, "run_refresh_protocol", return_value=payload))
        result = run_refresh_at("fixture@example.test", account_id=17, reuse_session=reuse_session)
        return result, run.call_args.args[0]


@pytest.mark.parametrize("slot", ["primary", "secondary_rust"])
@pytest.mark.parametrize("reuse_session,session_reused", [(True, True), (True, False), (False, False)])
def test_selected_rust_profile_reuses_complete_raw_for_cookie_hit_or_relogin(slot, reuse_session, session_reused):
    cached = {**saved_profile(), "cookies": [{"name": "sid", "value": "fixture", "domain": "chatgpt.com"}]}
    _, request = invoke(slot=slot, cached=cached, reuse_session=reuse_session, session_reused=session_reused)
    assert request.fingerprint == RAW
    assert request.device_id == "rust-device"
    assert request.strict_replay is False
    assert request.strict_vm is None
    assert request.strict_kernel_build is None
    assert len(request.cookies) == 2 + int(reuse_session)
    assert [cookie["name"] for cookie in request.cookies].count("sid") == int(reuse_session)
    assert {cookie["value"] for cookie in request.cookies if cookie["name"] == "oai-did"} == {"rust-device"}


def test_drifted_latest_snapshot_cannot_replace_selected_secondary_hardware():
    drifted = snapshot()
    drifted["raw_payload"].update(device_memory=2, hardware_concurrency=4, device_pixel_ratio=2.0)
    _, request = invoke(sources=[drifted, snapshot()])
    assert request.fingerprint == RAW


def test_python_cache_does_not_supply_raw_for_another_device():
    cached = {**saved_profile("python-device"), "device_snapshot": snapshot("python-device"),
              "cookies": [{"name": "sid", "value": "fixture", "domain": "chatgpt.com"}]}
    _, request = invoke(cached=cached)
    assert request.fingerprint == RAW
    assert len(request.cookies) == 2
    assert all(cookie["name"] == "oai-did" and cookie["value"] == "rust-device" for cookie in request.cookies)


def test_incomplete_legacy_projection_fails_before_native_instead_of_redrawing():
    with pytest.raises(bridge.SentinelRsResultInvalid, match="sentinel_rs_refresh_profile_incomplete"):
        invoke(sources=[])


def test_complete_legacy_projection_maps_reduced_and_high_entropy_versions_separately():
    selected = saved_profile()
    selected["browser_profile"].update(fingerprint_id="fp_fixture_original", country_code="JP", raw_timezone_iana="Asia/Tokyo")
    _, request = invoke(selected=selected, sources=[])
    assert request.fingerprint == RAW
    assert "js_heap_size_limit" not in request.fingerprint


def test_first_rust_profile_is_generated_only_without_an_existing_rust_slot():
    selected = {"device_id": "", "browser_profile": {}}
    _, request = invoke(slot="secondary_rust_missing", selected=selected, sources=[])
    assert request.fingerprint is None


def test_complete_independent_rust_cache_also_reuses_original_raw():
    selected = {"device_id": "primary-python", "browser_profile": {}}
    _, request = invoke(slot="secondary_rust_missing", selected=selected, cached=saved_profile())
    assert request.fingerprint == RAW


def test_raw_lookup_failure_is_a_safe_error_before_native_dispatch():
    with pytest.raises(bridge.SentinelRsResultInvalid, match="sentinel_rs_refresh_profile_sources_unavailable"):
        invoke(source_error=ValueError("private database failure"))


def test_raw_lookup_preserves_cooperative_cancellation():
    from core.auth.challenge import AuthCancelledError

    with pytest.raises(AuthCancelledError):
        invoke(source_error=AuthCancelledError("fixture cancellation"))


def test_refresh_result_facade_replacement_remains_effective_after_split():
    with patch.object(sentinel_rs, "_rust_refresh_result", return_value={"ok": False, "fixture_boundary": True}):
        result, _ = invoke()
    assert result == {"ok": False, "fixture_boundary": True}


@pytest.mark.parametrize("field,value", [
    ("screen_avail_width", 1919), ("screen_avail_height", 1079),
    ("outer_width", 1919), ("outer_height", 1159), ("color_depth", 32),
    ("js_heap_size_limit", 2147483648), ("webgl_vendor", "other vendor"),
    ("webgl_renderer", "other renderer"),
])
def test_incompatible_fixed_vm_projection_is_rejected_without_fabricating_raw(field, value):
    selected = saved_profile()
    selected["browser_profile"][field] = value
    with pytest.raises(bridge.SentinelRsResultInvalid, match="sentinel_rs_refresh_profile_incomplete"):
        invoke(selected=selected)


@pytest.mark.parametrize("kind", ["cancelled", "deactivated", "pending", "conflict", "fenced", "cleanup"])
@pytest.mark.parametrize("wrapped", [False, True])
def test_source_lookup_keeps_original_control_signal_even_when_wrapped(kind, wrapped):
    from core.auth.state_machine import CancellationRequested
    from core.operations import task_gateway
    from core.operations.runtime import OperationAccountDeactivated

    classes = {
        "cancelled": CancellationRequested, "deactivated": OperationAccountDeactivated,
        "pending": task_gateway.OperationSettlementPending,
        "conflict": task_gateway.OperationSettlementConflict,
        "fenced": task_gateway.OperationSettlementFenced,
    }
    original = (task_gateway.OperationResourceCleanupPending(
        cleanup=object(), resource_identity="fixture-resource",
    ) if kind == "cleanup" else classes[kind]("fixture-control"))
    error = RuntimeError("fixture-wrapper") if wrapped else original
    if wrapped:
        error.__cause__ = original
    with pytest.raises(type(original)) as caught:
        invoke(source_error=error)
    assert caught.value is original


def test_ordinary_vm_cannot_claim_reuse_of_a_custom_viewport():
    selected = saved_profile()
    selected["browser_profile"]["viewport_height"] = 900
    source = snapshot()
    source["raw_payload"]["viewport_h"] = 900
    with pytest.raises(bridge.SentinelRsResultInvalid, match="sentinel_rs_refresh_profile_incomplete"):
        invoke(selected=selected, sources=[source])


def test_ordinary_vm_rejects_observed_timezone_even_when_equal_to_raw_timezone():
    selected = saved_profile()
    selected["browser_profile"]["timezone_iana"] = "Asia/Tokyo"
    selected["browser_profile"]["raw_timezone_iana"] = "Asia/Tokyo"
    with pytest.raises(bridge.SentinelRsResultInvalid, match="sentinel_rs_refresh_profile_incomplete"):
        invoke(selected=selected)
