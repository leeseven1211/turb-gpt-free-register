"""Keep the native fingerprint envelope across process and facade boundaries."""
from __future__ import annotations

import json
import stat
import tempfile
from pathlib import Path
from unittest import mock

import pytest

from core.kernels.rust import sentinel_rs
from core.kernels.rust.sentinel_rs import bridge
from tests.storage_support import native_device_facts


def _snapshot():
    return {
        "capture_kind": "registration", "operation": "registration",
        "profile_driver": "sentinel_rs", "profile_source": "runtime",
        "device_id": "original-device", "raw_payload": {"user_agent": "raw-UA", "timezone_offset": -540},
        "kernel_build": {"fingerprint": "build-1"},
        "vm_observation": {"timezone": None},
    }


def _bound_snapshot():
    return {
        **_snapshot(), "id": 811, "digest": "a" * 64,
        "registration_driver": "sentinel_rs", "generator_version": "native-fp-v1",
        "emulation": "Chrome149",
        "binding": {"account_id": 7, "normalized_email": "fixture@example.test"},
    }


def test_read_accounts_preserves_the_native_sidecar_on_failure_salvage(tmp_path):
    native_device_facts.create_native_accounts(tmp_path / "accounts.db")
    snapshot = _snapshot()
    (tmp_path / "device_snapshot.json").write_text(json.dumps(snapshot))
    account = bridge.read_accounts(tmp_path / "accounts.db")[0]
    assert getattr(account, "device_snapshot", None) == snapshot


def test_registration_consumes_jsonl_snapshot_before_sqlite_result(tmp_path, monkeypatch):
    snapshot = _snapshot()
    script = tmp_path / "native"
    native_device_facts.write_native_executable(script, snapshot)
    script.chmod(script.stat().st_mode | stat.S_IXUSR)
    request = bridge.BridgeRequest(
        email="fixture@example.test", proxy="proxy", code_url="http://mail.invalid",
        binary=script, workdir=tmp_path, timeout_seconds=5, log_level="info",
    )
    result = bridge.run_registration_protocol(request)
    assert getattr(result, "device_snapshot", None) == snapshot


def test_protocol_failure_keeps_snapshot_when_sidecar_has_not_flushed(tmp_path):
    snapshot = _snapshot()
    script = tmp_path / "native"
    script.write_text(
        "#!/usr/bin/env python3\nimport json,sys\n"
        "caps=['checkpoint','landing','session','bootstrap','plan_check','totp_checkpoint','core_checkpoint','plan_slot']\n"
        "print(json.dumps({'v':1,'type':'ready','data':{'v':1,'capabilities':caps}}),flush=True)\n"
        "sys.stdin.readline()\n"
        f"print(json.dumps({{'type':'device_snapshot','data':{snapshot!r}}}),flush=True)\n"
        "raise SystemExit(3)\n",
    )
    script.chmod(script.stat().st_mode | stat.S_IXUSR)
    request = bridge.BridgeRequest(
        email="fixture@example.test", proxy="proxy", code_url="http://mail.invalid",
        binary=script, workdir=tmp_path, timeout_seconds=5, log_level="info",
    )
    with pytest.raises(bridge.SentinelRsFailed) as caught:
        bridge.run_registration_protocol(request)
    assert getattr(caught.value, "device_snapshot", None) == snapshot


def test_refresh_strict_input_uses_one_snapshot_source_and_defers_persistence(monkeypatch):
    snapshot = _snapshot()
    payload = {
        "ok": True, "access_token": "new-at", "device_id": "original-device",
        "device_snapshot": {**snapshot, "capture_kind": "operation", "operation": "refresh_at"},
        "session": {"accessToken": "new-at", "user": {"id": "u"}, "account": {"id": "a"}},
        "cookies": [], "methods": ["password"],
    }
    seen = []
    with mock.patch("core.storage.accounts.get_account", return_value={"id": 7, "email": "fixture@example.test"}), \
        mock.patch("core.accounts.credentials.get_account_login_credentials", return_value=("candidate", "")), \
        mock.patch("core.storage.accounts.protocol_sessions.load_session", return_value={"device_id": "foreign-cache", "cookies": [{"name": "old"}]}), \
        mock.patch("core.storage.accounts.device_profiles.load_profile", return_value={"device_id": "foreign-latest"}), \
        mock.patch("core.storage.accounts.protocol_sessions.save_session") as save, \
        mock.patch.object(bridge, "resolve_binary", return_value="/bin/true"), \
        mock.patch.object(bridge, "run_refresh_protocol", side_effect=lambda req, **kw: seen.append(req) or payload):
        result = sentinel_rs.run_refresh_at(
            "fixture@example.test", account_id=7, identity={"device_snapshot": snapshot},
            reuse_session=False, persist_session=False,
        )
    assert seen[0].device_id == "original-device"
    assert getattr(seen[0], "fingerprint", None) == snapshot["raw_payload"]
    assert getattr(seen[0], "strict_replay", None) is True
    assert getattr(seen[0], "strict_vm", None) == snapshot["vm_observation"]
    assert getattr(seen[0], "strict_kernel_build", None) == snapshot["kernel_build"]
    assert result["_device_snapshot"] == payload["device_snapshot"]
    assert result["_protocol_session"]["device_snapshot"] == payload["device_snapshot"]
    assert not save.called


def test_native_reset_facade_replays_original_facts_without_rebuilding_profile():
    snapshot = _snapshot()
    assert hasattr(sentinel_rs, "run_native_password_reset"), "public native reset facade is missing"
    with mock.patch.object(bridge, "resolve_binary", return_value="/bin/true"), \
        mock.patch.object(bridge, "run_password_reset_protocol", return_value={"ok": True}) as run:
        sentinel_rs.run_native_password_reset(
            "fixture@example.test", snapshot=snapshot, password="old-password", totp_secret="",
            account={"user_id": "u", "chatgpt_account_id": "a"},
            prepare_candidate=lambda: "candidate", before_dispatch=lambda: None,
            wait_for_otp=lambda after_ts: "123456",
        )
    args = run.call_args.kwargs
    assert args["fingerprint"] == snapshot["raw_payload"]
    assert args["device_id"] == snapshot["device_id"]
    assert args["strict_vm"] == snapshot["vm_observation"]
    assert args["strict_kernel_build"] == snapshot["kernel_build"]


def test_registration_cleanup_unlinks_its_files_without_following_symlinks(tmp_path):
    workdir = Path(tempfile.mkdtemp(prefix="turb-sentinel-rs-", dir=tmp_path))
    work_stat = workdir.stat()
    protected = tmp_path / "protected"
    protected.mkdir()
    protected_file = protected / "user-file"
    protected_file.write_text("keep")
    (workdir / "nested").mkdir()
    (workdir / "nested" / "native.sqlite").write_text("temporary")
    (workdir / "linked-user-directory").symlink_to(protected, target_is_directory=True)
    assert hasattr(sentinel_rs, "_cleanup_registration_workdir"), "individual file cleanup is missing"
    sentinel_rs._cleanup_registration_workdir(workdir, (work_stat.st_dev, work_stat.st_ino))
    assert not workdir.exists()
    assert protected_file.read_text() == "keep"


def test_registration_cleanup_preserves_a_replaced_workdir(tmp_path):
    workdir = tmp_path / "turb-sentinel-rs-replaced"
    workdir.mkdir()
    child = workdir / "user-file"
    child.write_text("keep")
    assert hasattr(sentinel_rs, "_cleanup_registration_workdir"), "individual file cleanup is missing"
    sentinel_rs._cleanup_registration_workdir(workdir, (-1, -1))
    assert child.read_text() == "keep"


def test_salvage_rejects_python_placeholder_as_native_registration_evidence(tmp_path):
    native_device_facts.create_native_accounts(tmp_path / "accounts.db")
    placeholder = {
        "capture_kind": "registration", "operation": "registration",
        "profile_driver": "sentinel_rs", "profile_source": "local_placeholder",
        "device_id": "python-device", "raw_payload": {"browser_type": "sentinel_rs"},
    }
    (tmp_path / "device_snapshot.json").write_text(json.dumps(placeholder))
    failure = bridge.SentinelRsFailed("native failed")
    failure.device_snapshot = placeholder
    with mock.patch(
        "core.registration.checkpoints.save_protocol_password_checkpoint",
        return_value={"account_id": 7},
    ):
        sentinel_rs._salvage_kernel_account(
            failure, workdir=tmp_path, email="fixture@example.test",
            proxy="proxy", email_source="generic_api",
        )
    assert getattr(failure.kernel_account, "device_snapshot", None) is None


def _strict_refresh(snapshot, *, persist_session=False, returned_device_id="source"):
    payload = {
        "ok": True, "access_token": "new-at", "device_id": snapshot["device_id"],
        "device_snapshot": {**snapshot, "capture_kind": "operation", "operation": "refresh_at"},
        "browser_profile": {"user_agent": "projected-UA", "screen_width": 999},
        "session": {"accessToken": "new-at", "user": {"id": "u"}, "account": {"id": "a"}},
        "cookies": [{"name": "__Secure-next-auth.session-token", "value": "cookie", "domain": "chatgpt.com"}],
        "methods": ["password"],
        "_registration_replay": {"registration_snapshot_id": 999, "snapshot_digest": "f" * 64},
    }
    if returned_device_id is None:
        payload.pop("device_id")
    elif returned_device_id != "source":
        payload["device_id"] = returned_device_id
    with mock.patch("core.storage.accounts.get_account", return_value={"id": 7, "email": "fixture@example.test"}), \
        mock.patch("core.accounts.credentials.get_account_login_credentials", return_value=("candidate", "")), \
        mock.patch("core.storage.accounts.device_profiles.load_profile", return_value={}), \
        mock.patch("core.storage.accounts.device_profiles.remember_session"), \
        mock.patch("core.accounts.device_capture.persist_captured_snapshot", return_value={"ok": True}), \
        mock.patch("core.storage.accounts.protocol_sessions.save_session", return_value=True) as save, \
        mock.patch.object(bridge, "resolve_binary", return_value="/bin/true"), \
        mock.patch.object(bridge, "run_refresh_protocol", return_value=payload):
        result = sentinel_rs.run_refresh_at(
            "fixture@example.test", account_id=7, identity={"device_snapshot": snapshot},
            reuse_session=False, persist_session=persist_session,
        )
    return result, save.call_args


def test_strict_private_session_keeps_raw_profile_and_loader_source_for_fenced_writeback():
    from core.storage.accounts import password_recovery

    snapshot = _bound_snapshot()
    result, _ = _strict_refresh(snapshot)
    private = result["_protocol_session"]
    assert private["browser_profile"] == snapshot["raw_payload"]
    assert private["_registration_replay"] == {
        "profile_driver": "sentinel_rs", "registration_snapshot_id": snapshot["id"],
        "snapshot_digest": snapshot["digest"], "kernel_build": snapshot["kernel_build"],
        "device_id": snapshot["device_id"], "generator_version": snapshot["generator_version"],
        "emulation": snapshot["emulation"], "binding": snapshot["binding"],
    }
    expected = native_device_facts.expected_replay(private)
    native_device_facts.validate_private_session(private, result["session"], snapshot, expected)
    private["browser_profile"]["user_agent"] = "changed-after-return"
    assert snapshot["raw_payload"]["user_agent"] == "raw-UA"


def test_forged_strict_session_marker_cannot_replace_checkpoint_source():
    from core.storage.accounts import password_recovery

    snapshot = _bound_snapshot()
    result, _ = _strict_refresh(snapshot)
    private = result["_protocol_session"]
    expected = native_device_facts.expected_replay(private)
    private["_registration_replay"]["snapshot_digest"] = "b" * 64
    with pytest.raises(password_recovery.PasswordRecoveryError, match="protocol_session_invalid"):
        native_device_facts.validate_private_session(private, result["session"], snapshot, expected)

def test_strict_cache_write_preserves_loader_marker_and_raw_structure():
    snapshot = _bound_snapshot()
    result, saved = _strict_refresh(snapshot, persist_session=True)
    assert result["session_cache_status"] == "saved"
    private = saved.args[2]
    assert private["browser_profile"] == snapshot["raw_payload"]
    assert private["_registration_replay"]["registration_snapshot_id"] == snapshot["id"]
    assert private["_registration_replay"]["snapshot_digest"] == snapshot["digest"]
    assert private["_registration_replay"]["binding"] == snapshot["binding"]


def test_strict_success_without_observed_native_device_id_is_rejected():
    with pytest.raises(bridge.SentinelRsResultInvalid, match="device_id"):
        _strict_refresh(_bound_snapshot(), returned_device_id=None)


def test_strict_success_with_different_native_device_id_is_rejected():
    with pytest.raises(bridge.SentinelRsResultInvalid, match="device_id"):
        _strict_refresh(_bound_snapshot(), returned_device_id="different-native-device")


def test_native_registration_profile_does_not_claim_unobserved_timezone_and_consumers_stay_valid():
    from core.accounts.device_profile_service import build_protocol_identity
    from core.kernels.rust.sentinel_rs.device_bridge import native_registration_profile

    snap = {
        "capture_kind": "registration", "operation": "registration",
        "profile_driver": "sentinel_rs", "profile_source": "runtime",
        "generator_version": "sentinel-rs/device-fingerprint-v1/vm-observation-v2",
        "device_id": "native-did",
        "raw_payload": {
            "screen_width": 1920, "screen_height": 1080, "device_pixel_ratio": 1,
            "hardware_concurrency": 8, "device_memory": 8,
            "platform": "Win32", "sec_ch_ua_platform": '"Windows"',
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/146.0.0.0 Safari/537.36",
            "browser_version": "146.0.0.0", "vendor": "Google Inc.",
            "locale": "en-US", "lang_full": "en-US,en;q=0.9", "impersonate": "Profile.Chrome146",
            "timezone": "America/New_York",
        },
        "vm_observation": {
            "screen": {"width": 1920, "height": 1080, "availWidth": 1920, "availHeight": 1040, "colorDepth": 24},
            "window": {"innerWidth": 1920, "innerHeight": 950, "outerWidth": 1920, "outerHeight": 1040, "devicePixelRatio": 1},
            "navigator": {
                "userAgent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/146.0.0.0 Safari/537.36",
                "platform": "Win32", "hardwareConcurrency": 8, "deviceMemory": 8, "maxTouchPoints": 0,
            },
            "webgl_vendor": "Google Inc. (NVIDIA)",
            "webgl_renderer": "ANGLE (NVIDIA, D3D11)",
            "timezone_status": "unavailable",
            "timezone_iana": "America/New_York",
        },
    }
    projected = native_registration_profile(snap)
    assert projected is not None
    assert projected["timezone_iana"] is None

    consumed = build_protocol_identity({"device_id": "native-did", "browser_profile": projected})
    assert consumed["browser_profile"]["timezone_iana"]
    assert consumed["browser_profile"]["timezone_iana"] != "None"

    snap["vm_observation"]["timezone_status"] = "observed"
    snap["vm_observation"]["timezone_iana"] = " Asia/Tokyo "
    observed = native_registration_profile(snap)
    assert observed["timezone_iana"] == "Asia/Tokyo"
