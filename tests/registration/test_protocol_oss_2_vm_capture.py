"""Offline checks for observations from the actual upstream Node VM."""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from core.kernels.protocol.protocol_oss_2.upstream import sentinel_quickjs


_SCRIPT = Path(sentinel_quickjs.__file__).with_name("openai_sentinel_quickjs.js")
_SDK = """var SentinelSDK=function(t){
function O(){}
O.prototype.getRequirementsToken=async function(){return 'fixture-request';};
var E=new O;
function Rn(){} function D(){} async function je(){return 'fixture-token';}
t.init=async function(){navigator.vendor='sdk-exposed-vendor';};
return t,t.token=je,t}({});"""


def test_offline_vm_observation_reports_exposed_values_instead_of_input():
    # A copied input would wrongly retain the supplied GPU and window values.
    completed = subprocess.run(
        ["node", str(_SCRIPT)],
        input=json.dumps({
            "action": "device_snapshot", "screen_width": 1366, "screen_height": 768,
            "user_agent": "fixture-UA", "platform": "fixture-platform",
            "language": "en-US", "languages": ["en-US", "ja"], "timezone": "Asia/Tokyo",
            "webgl_vendor": "input-only-GPU", "outer_height": 111,
        }),
        capture_output=True, text=True, timeout=10,
    )
    assert completed.returncode == 0, completed.stderr
    data = json.loads(completed.stdout)
    observed = data["vm_observation"]
    assert observed["navigator"]["userAgent"] == "fixture-UA"
    assert observed["navigator"]["platform"] == "fixture-platform"
    assert observed["navigator"]["deviceMemory"] == {"state": "undefined"}
    assert observed["screen"]["width"] == 1366
    assert observed["window"]["outerHeight"] == 848
    assert observed["webgl"]["vendor"] == "Google Inc. (Intel)"
    assert observed["timezone"]["offset_minutes"] == -540
    assert data["vm_build"]["node"].startswith("v")
    assert data["vm_build"]["v8"]
    assert data["vm_build"]["icu"]


def test_python_preserves_tokens_and_attaches_observed_build_hashes(tmp_path):
    sdk_file = tmp_path / "sdk.js"
    sdk_file.write_text("fixture-sdk", encoding="utf-8")
    observations = []
    collector = SimpleNamespace(observe_vm=lambda value, **kwargs: observations.append((value, kwargs)))
    session = SimpleNamespace(device_capture=collector)
    results = [
        {"request_p": "fixture-request", "vm_observation": {"navigator": {"userAgent": "actual"}},
         "vm_build": {"node": "v24", "icu": "78", "v8": "13"}},
        {"token": "fixture-token", "so_token": "fixture-so",
         "vm_observation": {"window": {"outerHeight": 848}},
         "vm_build": {"node": "v24", "icu": "78", "v8": "13"}},
    ]
    with (
        patch.object(sentinel_quickjs, "_ensure_sdk_file", return_value=sdk_file),
        patch.object(sentinel_quickjs, "_run_quickjs_action", side_effect=results) as run,
        patch.object(sentinel_quickjs, "_fetch_sentinel_challenge", return_value={"token": "challenge"}),
    ):
        result = sentinel_quickjs.get_sentinel_token_via_quickjs(
            session, "device", user_agent="fixture-UA",
        )
    assert result == ("fixture-token", "fixture-so")
    assert len(observations) == 2
    assert [item[1]["action"] for item in observations] == ["requirements", "solve"]
    assert observations[0][0] == {"navigator": {"userAgent": "actual"}}
    assert observations[1][1]["build"]["sdk_sha256"] == hashlib.sha256(b"fixture-sdk").hexdigest()
    assert observations[1][1]["build"]["script_sha256"] == hashlib.sha256(_SCRIPT.read_bytes()).hexdigest()
    assert all(call.kwargs["payload"]["capture_device_environment"] is True for call in run.call_args_list)


def test_business_vm_observation_reads_sdk_exposure_and_loaded_source_hash(tmp_path):
    sdk_file = tmp_path / "sdk.js"
    sdk_file.write_text(_SDK, encoding="utf-8")
    result = sentinel_quickjs._run_quickjs_action(
        action="requirements", sdk_file=sdk_file, quickjs_script=_SCRIPT,
        payload={"capture_device_environment": True, "vendor": "input-vendor"}, timeout_ms=10000,
    )
    assert result["request_p"] == "fixture-request"
    assert result["vm_observation"]["navigator"]["vendor"] == "sdk-exposed-vendor"
    assert result["vm_build"]["sdk_sha256"] == hashlib.sha256(_SDK.encode()).hexdigest()
    assert result["vm_build"]["script_sha256"] == hashlib.sha256(_SCRIPT.read_bytes()).hexdigest()


def test_loaded_node_hash_wins_over_a_later_file_replacement(tmp_path):
    sdk_file = tmp_path / "sdk.js"
    sdk_file.write_text("replacement", encoding="utf-8")
    observations = []
    collector = SimpleNamespace(observe_vm=lambda value, **kwargs: observations.append(kwargs))
    sentinel_quickjs._observe_vm_result(
        collector,
        {"vm_observation": {"navigator": {}},
         "vm_build": {"sdk_sha256": "a" * 64, "script_sha256": "b" * 64}},
        action="requirements", sdk_file=sdk_file, script=_SCRIPT,
    )
    assert observations[0]["build"]["sdk_sha256"] == "a" * 64
    assert observations[0]["build"]["script_sha256"] == "b" * 64


def test_observation_failure_cannot_change_successful_token_result(tmp_path, caplog):
    caplog.set_level("WARNING", logger=sentinel_quickjs.__name__)
    sdk_file = tmp_path / "sdk.js"
    sdk_file.write_text("fixture-sdk", encoding="utf-8")
    attempted = []

    def fail_capture(*args, **kwargs):
        attempted.append(True)
        raise RuntimeError("private-value-must-not-escape")

    session = SimpleNamespace(device_capture=SimpleNamespace(observe_vm=fail_capture))
    with (
        patch.object(sentinel_quickjs.logger, "parent", None),
        patch.object(sentinel_quickjs.logger, "handlers", [caplog.handler]),
        patch.object(sentinel_quickjs, "_ensure_sdk_file", return_value=sdk_file),
        patch.object(sentinel_quickjs, "_run_quickjs_action", side_effect=[
            {"request_p": "fixture-request", "vm_observation": {"navigator": {}}},
            {"token": "fixture-token", "so_token": "", "vm_observation": {"navigator": {}}},
        ]),
        patch.object(sentinel_quickjs, "_fetch_sentinel_challenge", return_value={"token": "challenge"}),
    ):
        assert sentinel_quickjs.get_sentinel_token_via_quickjs(session, "device") == ("fixture-token", "")
    assert len(attempted) == 2
    assert "private-value-must-not-escape" not in caplog.text
    assert "observation_failed" in caplog.text


def test_session_without_collector_keeps_original_action_payload(tmp_path):
    sdk_file = tmp_path / "sdk.js"
    sdk_file.write_text("fixture-sdk", encoding="utf-8")
    with (
        patch.object(sentinel_quickjs, "_ensure_sdk_file", return_value=sdk_file),
        patch.object(sentinel_quickjs, "_run_quickjs_action", side_effect=[
            {"request_p": "fixture-request"}, {"token": "fixture-token", "so_token": ""},
        ]) as run,
        patch.object(sentinel_quickjs, "_fetch_sentinel_challenge", return_value={"token": "challenge"}),
    ):
        assert sentinel_quickjs.get_sentinel_token_via_quickjs(SimpleNamespace(), "device") == ("fixture-token", "")
    assert all("capture_device_environment" not in call.kwargs["payload"] for call in run.call_args_list)


def test_missing_vm_observation_records_a_safe_collector_diagnostic(tmp_path):
    diagnostics = []
    collector = SimpleNamespace(
        observe_vm=lambda *args, **kwargs: None,
        diagnostic=lambda code, error=None: diagnostics.append((code, error)),
    )
    sentinel_quickjs._observe_vm_result(
        collector, {"request_p": "secret-proof"}, action="requirements",
        sdk_file=tmp_path / "unused-sdk.js", script=_SCRIPT,
    )
    assert diagnostics == [("vm_observation_missing", None)]
