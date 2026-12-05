# -*- coding: utf-8 -*-
"""代理池注册目标预检：sentinel 原生 403 与池退役联动。"""
from __future__ import annotations

import subprocess
from pathlib import Path
from unittest.mock import Mock, patch

from core.proxy import pool as proxy_pool
from core.proxy.preflight import TargetPreflightResult, registration_target_preflight


def _completed(returncode: int, stdout: str = "", stderr: str = "") -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess(["sentinel-rs"], returncode, stdout, stderr)


def test_sentinel_preflight_passes_proxy_through_env_and_classifies_warmup_403():
    proxy = "http://user:secret@203.0.113.9:8080"
    with patch("core.proxy.preflight._registration_driver", return_value="sentinel_rs"), \
            patch("core.kernels.rust.sentinel_rs.bridge.resolve_binary", return_value=Path("/bin/echo")), \
            patch("core.proxy.preflight.subprocess.run", return_value=_completed(
                1, "", "WARN [warmup] 第 4/4 次失败: HTTP 403: <html>",
            )) as run:
        result = registration_target_preflight(proxy)

    assert result.ok is False
    assert result.code == "chatgpt_preflight_warmup_403"
    command = run.call_args.args[0]
    assert "--proxy" not in command
    assert run.call_args.kwargs["env"]["SENTINEL_PROXY"] == proxy
    assert proxy not in result.detail


def test_sentinel_preflight_success_is_accepted():
    with patch("core.proxy.preflight._registration_driver", return_value="sentinel_rs"), \
            patch("core.kernels.rust.sentinel_rs.bridge.resolve_binary", return_value=Path("/bin/echo")), \
            patch("core.proxy.preflight.subprocess.run", return_value=_completed(
                0, "warmup          : ok（第 1 次）oai-did=deadbeef…",
            )):
        result = registration_target_preflight("http://203.0.113.9:8080")

    assert result.ok is True
    assert result.code == "chatgpt_preflight_ok"


def test_pool_check_retires_a_resource_rejected_by_target_preflight():
    anchor = {"proxy_url": "http://203.0.113.9:8080", "endpoint": "203.0.113.9:8080",
              "exit_ip": "198.51.100.8", "region": "VN"}
    resource = {"anchor_lease_id": "lease-1", "provider": "proxy_pool"}
    policy = {"min_ttl": 300, "max_age": 60}
    with patch("core.proxy.pool.record_store.get_row_by", return_value=anchor), \
            patch("core.proxy.provider._validate_proxy_with_retries", return_value=("198.51.100.8", "VN")), \
            patch("config.proxy.PROXY_POOL_REGISTRATION_PREFLIGHT_ENABLED", True), \
            patch("core.proxy.preflight.registration_target_preflight",
                  return_value=TargetPreflightResult(False, "chatgpt_preflight_warmup_403")) as preflight, \
            patch("core.proxy.pool.store.finish_check", return_value=True) as finish, \
            patch("core.proxy.pool._retire") as retire:
        proxy_pool._check(resource, policy)

    preflight.assert_called_once_with(anchor["proxy_url"], exit_ip=anchor["exit_ip"])
    finish.assert_called_once()
    kwargs = finish.call_args.kwargs
    assert kwargs["success"] is False
    assert kwargs["failure_code"] == "chatgpt_preflight_warmup_403"
    assert kwargs["max_failures"] == 3
    retire.assert_called_once_with(resource)


def test_preflight_country_list_skips_stable_countries():
    with patch("config.proxy.PROXY_POOL_REGISTRATION_PREFLIGHT_ENABLED", True), \
            patch("config.proxy.PROXY_POOL_REGISTRATION_PREFLIGHT_COUNTRIES", ["VN", "IN"]):
        assert proxy_pool._registration_preflight_required("VN") is True
        assert proxy_pool._registration_preflight_required("IN") is True
        assert proxy_pool._registration_preflight_required("JP") is False
    with patch("config.proxy.PROXY_POOL_REGISTRATION_PREFLIGHT_ENABLED", True), \
            patch("config.proxy.PROXY_POOL_REGISTRATION_PREFLIGHT_COUNTRIES", []):
        assert proxy_pool._registration_preflight_required("JP") is True
