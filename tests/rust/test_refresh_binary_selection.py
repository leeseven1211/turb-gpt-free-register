"""普通 Rust 刷新产物与注册、严格设备回放的原产物分开选择。"""
from __future__ import annotations

import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

import config
from config import env_loader, runtime, schema
from core.kernels.rust.sentinel_rs import bridge, run_refresh_at


def executable(tmp_path, name):
    path = tmp_path / name
    path.write_text("#!/bin/sh\nexit 0\n")
    path.chmod(0o700)
    return path


def invoke_refresh(*, replay=False):
    identity = {
        "device_id": "fixture-device",
        "fingerprint": {"fixture": True},
        "strict_vm": {"observed": True},
        "strict_kernel_build": {"fingerprint": "fixture-original-build"},
    } if replay else None
    with (
        patch.object(bridge, "resolve_binary", return_value=Path("/fixture/original")) as original,
        patch.object(bridge, "resolve_refresh_binary", return_value=Path("/fixture/refresh"), create=True) as refresh,
        patch.object(bridge, "run_refresh_protocol", return_value={"ok": False, "error_code": "fixture-failure"}) as run,
        patch("core.storage.accounts.get_account", return_value={"id": 17, "email": "fixture@example.test"}),
        patch("core.accounts.credentials.get_account_login_credentials", return_value=("fixture-password", "fixture-totp")),
        patch("core.storage.accounts.device_profiles.load_profile", return_value=None),
    ):
        run_refresh_at("fixture@example.test", account_id=17, identity=identity, reuse_session=False)
    return run.call_args.args[0], original, refresh


def test_ordinary_refresh_selects_the_refresh_artifact():
    request, original, refresh = invoke_refresh()
    assert request.binary == Path("/fixture/refresh")
    assert request.strict_replay is False
    original.assert_not_called()
    refresh.assert_called_once_with()


def test_strict_refresh_keeps_the_original_artifact_and_build_evidence():
    request, original, refresh = invoke_refresh(replay=True)
    assert request.binary == Path("/fixture/original")
    assert request.strict_replay is True
    assert request.strict_kernel_build == {"fingerprint": "fixture-original-build"}
    original.assert_called_once_with()
    refresh.assert_not_called()


def test_empty_refresh_config_preserves_the_original_resolver(monkeypatch):
    monkeypatch.delenv("TURB_SENTINEL_RS_REFRESH_BIN", raising=False)
    monkeypatch.setattr(config, "sentinel_rs", SimpleNamespace(SENTINEL_RS_REFRESH_BIN=""), raising=False)
    with patch.object(bridge, "resolve_binary", return_value=Path("/fixture/original")) as original:
        assert bridge.resolve_refresh_binary() == Path("/fixture/original")
    original.assert_called_once_with()


def test_refresh_runtime_path_does_not_change_registration_path(tmp_path, monkeypatch):
    original = executable(tmp_path, "original")
    refresh = executable(tmp_path, "refresh")
    monkeypatch.setenv("TURB_SENTINEL_RS_BIN", str(original))
    monkeypatch.delenv("TURB_SENTINEL_RS_REFRESH_BIN", raising=False)
    monkeypatch.setattr(config, "sentinel_rs", SimpleNamespace(SENTINEL_RS_REFRESH_BIN=str(refresh)), raising=False)
    assert bridge.resolve_refresh_binary() == refresh
    assert bridge.resolve_binary() == original


def test_refresh_deployment_pin_precedes_runtime_config(tmp_path, monkeypatch):
    pinned = executable(tmp_path, "pinned-refresh")
    monkeypatch.setenv("TURB_SENTINEL_RS_REFRESH_BIN", str(pinned))
    monkeypatch.setattr(config, "sentinel_rs", SimpleNamespace(SENTINEL_RS_REFRESH_BIN="/fixture/stale"), raising=False)
    assert bridge.resolve_refresh_binary() == pinned


def test_invalid_refresh_path_fails_without_using_the_original(monkeypatch):
    monkeypatch.setenv("TURB_SENTINEL_RS_REFRESH_BIN", "/fixture/missing-refresh")
    with patch.object(bridge, "resolve_binary") as original:
        with pytest.raises(bridge.SentinelRsUnavailable, match="SENTINEL_RS_REFRESH_BIN"):
            bridge.resolve_refresh_binary()
    original.assert_not_called()


def test_refresh_pin_is_bootstrap_and_cannot_be_replaced_by_runtime_values(monkeypatch):
    monkeypatch.setenv("TURB_SENTINEL_RS_REFRESH_BIN", "/fixture/pinned-refresh")
    assert runtime.is_bootstrap_key("TURB_SENTINEL_RS_REFRESH_BIN")
    with pytest.raises(ValueError, match="runtime_config_bootstrap_forbidden"):
        with runtime.pinned_values({"TURB_SENTINEL_RS_REFRESH_BIN": "/fixture/replacement"}):
            pass
    assert os.environ["TURB_SENTINEL_RS_REFRESH_BIN"] == "/fixture/pinned-refresh"


def test_runtime_projection_preserves_the_refresh_and_original_deployment_pins(monkeypatch):
    monkeypatch.setenv("TURB_SENTINEL_RS_REFRESH_BIN", "/fixture/pinned-refresh")
    monkeypatch.setenv("TURB_SENTINEL_RS_BIN", "/fixture/pinned-original")
    state = runtime.capture_state()
    try:
        with (
            patch.dict(os.environ, dict(os.environ), clear=True),
            patch.object(env_loader, "dotenv_loading_disabled", return_value=False),
            patch.object(env_loader, "read_env_file", return_value={}),
            patch.object(runtime, "_automatic_database_allowed", return_value=True),
            patch.object(runtime, "_repository", return_value=SimpleNamespace(read_values=lambda: {
                "SENTINEL_RS_BIN": "/fixture/runtime-original",
                "SENTINEL_RS_REFRESH_BIN": "/fixture/runtime-refresh",
            })),
        ):
            runtime.load_values(force=True)
            assert bridge.configured_refresh_binary() == "/fixture/pinned-refresh"
            assert bridge.configured_binary() == "/fixture/pinned-original"
    finally:
        runtime.restore_state(state)


def test_refresh_path_is_an_editable_account_setting_with_empty_default():
    field = schema.CONFIG_SCHEMA["SENTINEL_RS_REFRESH_BIN"]
    assert field.module == "config.sentinel_rs"
    assert field.group == "账号补全"
    assert schema.schema_default("SENTINEL_RS_REFRESH_BIN") == ""
    assert schema.validate_config_updates({"SENTINEL_RS_REFRESH_BIN": "/fixture/refresh"}) == {
        "SENTINEL_RS_REFRESH_BIN": "/fixture/refresh",
    }
