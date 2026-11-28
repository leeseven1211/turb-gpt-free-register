"""Deployment pins survive runtime config projection without changing stored values."""
from __future__ import annotations

import builtins
import os
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from config import env_loader, runtime
from core.kernels.rust.sentinel_rs import bridge


def test_deployment_pin_is_resolved_before_runtime_config_import(monkeypatch):
    monkeypatch.setenv("TURB_SENTINEL_RS_BIN", "/opt/turb/artifacts/sentinel-v3")
    monkeypatch.setenv("SENTINEL_RS_BIN", "/opt/old/sentinel")
    original_import = builtins.__import__

    def reject_config(name, *args, **kwargs):
        if name == "config":
            raise AssertionError("deployment pin must precede runtime config")
        return original_import(name, *args, **kwargs)

    with patch("builtins.__import__", side_effect=reject_config):
        assert bridge.configured_binary() == "/opt/turb/artifacts/sentinel-v3"


def test_deployment_pin_survives_authoritative_runtime_projection(monkeypatch):
    monkeypatch.setenv("TURB_SENTINEL_RS_BIN", "/opt/turb/artifacts/sentinel-v3")
    monkeypatch.setenv("SENTINEL_RS_BIN", "/opt/stale/environment")
    state = runtime.capture_state()
    try:
        with (
            patch.dict(os.environ, dict(os.environ), clear=True),
            patch.object(env_loader, "dotenv_loading_disabled", return_value=False),
            patch.object(env_loader, "read_env_file", return_value={
                "TURB_SENTINEL_RS_BIN": "/opt/stale/file",
            }),
            patch.object(runtime, "_automatic_database_allowed", return_value=True),
            patch.object(runtime, "_repository", return_value=SimpleNamespace(
                read_values=lambda: {"SENTINEL_RS_BIN": "/opt/database/configured"},
            )),
        ):
            runtime.load_values(force=True)
            assert os.environ["SENTINEL_RS_BIN"] == "/opt/database/configured"
            assert os.environ["TURB_SENTINEL_RS_BIN"] == "/opt/turb/artifacts/sentinel-v3"
    finally:
        runtime.restore_state(state)


def test_runtime_snapshot_cannot_override_deployment_pin():
    with pytest.raises(ValueError, match="runtime_config_bootstrap_forbidden"):
        with runtime.pinned_values({"TURB_SENTINEL_RS_BIN": "/opt/database/override"}):
            pass


def test_without_deployment_pin_existing_runtime_config_still_wins(monkeypatch):
    import config

    monkeypatch.delenv("TURB_SENTINEL_RS_BIN", raising=False)
    monkeypatch.setenv("SENTINEL_RS_BIN", "/opt/stale/environment")
    monkeypatch.setattr(config, "sentinel_rs", SimpleNamespace(SENTINEL_RS_BIN="/opt/database/configured"),
                        raising=False)
    assert bridge.configured_binary() == "/opt/database/configured"
