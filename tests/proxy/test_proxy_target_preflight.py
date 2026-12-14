# -*- coding: utf-8 -*-
"""代理池注册目标预检：sentinel 原生 403 与池退役联动。"""
from __future__ import annotations

import subprocess
import threading
from pathlib import Path
from unittest.mock import patch

import pytest

from core.proxy import pool, pool_v2
from core.proxy.preflight import TargetPreflightResult, registration_target_preflight
from core.storage.proxy import pool as store
from tests.support_pg import PostgresTestCase


from tests.storage_support import proxy_record_facts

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


class ProxyCandidatePreflightTests(PostgresTestCase):
    def test_target_preflight_rejection_never_publishes_candidate(self):
        url = "http://203.0.113.9:8080"
        options = {"urls": [url], "region": "VN"}
        profile = pool._profile_key("proxy_pool", options)
        state = pool_v2.ProducerState(profile, "proxy_pool", options, "VN")
        slot = store.reserve_slot(profile, "proxy_pool", max_size=2, timeout=60)
        self.assertIsNotNone(slot)

        with patch.multiple("config.proxy", PROXY_POOL_SOURCE="manual", PROXY_POOL=[url],
                            PROXY_POOL_PREFLIGHT_MODE="rust", PROXY_1024_API_TIMEOUT=8), \
             patch.object(pool_v2, "_STOP", threading.Event()), \
             patch("core.proxy.provider._validate_proxy_with_retries", return_value=("198.51.100.8", "VN")), \
             patch("core.proxy.preflight.registration_target_preflight",
                   return_value=TargetPreflightResult(False, "chatgpt_preflight_warmup_403")) as preflight:
            pool_v2._validate_and_publish(state, slot, url)

        preflight.assert_called_once_with(url, timeout=8)
        resource = proxy_record_facts.find_proxy_pool_resources_by_resource_id(slot["resource_id"])
        self.assertEqual(resource["state"], "failed")
        self.assertEqual(resource["last_error_code"], "chatgpt_preflight_warmup_403")
        self.assertEqual(proxy_record_facts.count_proxy_leases(), 0)
        self.assertIsNone(store.claim(profile, min_ttl=300, correlation={"purpose": "registration"}))


@pytest.mark.parametrize(("mode", "expected"), [
    ("rust", (True, "rust-ok")),
    ("light", (False, "light-rejected")),
    ("off", (True, "off")),
])
def test_preflight_dispatches_to_the_configured_mode(mode, expected):
    url = "http://203.0.113.9:8080"
    with patch("core.proxy.preflight.registration_target_preflight",
               return_value=TargetPreflightResult(True, "rust-ok")) as rust, \
         patch("core.proxy.preflight._http_preflight",
               return_value=TargetPreflightResult(False, "light-rejected")) as light:
        assert pool_v2._preflight_ok(url, mode, timeout=7) == expected

    if mode == "rust":
        rust.assert_called_once_with(url, timeout=7)
    else:
        rust.assert_not_called()
    if mode == "light":
        light.assert_called_once_with(url, timeout=7)
    else:
        light.assert_not_called()
