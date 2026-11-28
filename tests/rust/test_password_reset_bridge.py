"""Native reset frames must stay behind the Python credential and lease fences."""
from __future__ import annotations

import json
import stat
from pathlib import Path

import pytest

from core.kernels.rust.sentinel_rs import bridge


_CHILD = '''#!/usr/bin/env python3
import json, os, sys
def emit(kind, data):
    print(json.dumps({"v":1,"type":kind,"data":data}), flush=True)
def recv():
    text = sys.stdin.readline()
    if not text:
        raise SystemExit(0)
    value = json.loads(text)
    with open(os.environ["RESET_TRACE"],"a") as stream:
        stream.write(json.dumps(value)+"\\n")
    return value
assert sys.argv[1:] == ["password-reset", "--protocol"]
emit("ready", {})
start = recv()["data"]
assert start["strict_replay"] is True
assert start["resend_count"] == 1
assert start["fingerprint"] == {"user_agent":"raw-UA", "timezone_offset":-540}
assert start["device_id"] == "original-device"
mode = os.environ.get("RESET_MODE", "")
email = "intruder@example.test" if mode == "wrong-email" else start["email"]
if mode == "success-without-fences":
    emit("result", {"ok":True,"reset_accepted":True})
    raise SystemExit(0)
if mode == "dispatch-before-commit":
    emit("password_dispatch", {"request_id":"dispatch-1","email":email})
    recv()
    raise SystemExit(0)
if mode in {"otp", "otp-timeout-retry"}:
    emit("otp_request", {"challenge_id":"otp-1","email":email,"after_ts":1700000000})
    response=recv()
    assert response["type"] == "otp_response"
    if mode == "otp-timeout-retry":
        assert response["data"]["status"] == "timeout"
        emit("otp_request", {"challenge_id":"otp-2","email":email,"after_ts":1700000020})
        response=recv()
    assert response["data"]["code"] == "123456"
commit_id = "" if mode == "empty-request-id" else "commit-1"
emit("password_commit", {"request_id":commit_id,"email":email})
commit = recv()
assert commit["type"] == "password_commit_response"
assert commit["data"]["persisted"] is True
assert commit["data"]["candidate"] == "durable-new-password"
emit("password_dispatch", {"request_id":"commit-1" if mode == "duplicate-request-id" else "dispatch-1","email":email})
dispatch = recv()
assert dispatch["type"] == "password_dispatch_response"
assert dispatch["data"]["allowed"] is True
if mode == "exit-after-dispatch":
    raise SystemExit(3)
if mode == "cancel-after-dispatch":
    import time
    while True:
        time.sleep(0.05)
emit("result", {"ok":True,"reset_accepted":True,"mutation_submitted":True,
                "remote_request_started":True,"candidate":"durable-new-password"})
'''


def _call(tmp_path: Path, monkeypatch, **overrides):
    path = tmp_path / "native-reset"
    path.write_text(_CHILD, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    trace = tmp_path / "trace.jsonl"
    monkeypatch.setenv("RESET_TRACE", str(trace))
    assert hasattr(bridge, "run_password_reset_protocol"), "native reset bridge is missing"
    values = {
        "email": "fixture@example.test", "password": "old-password",
        "totp_secret": "", "proxy": "socks5h://fixture.invalid:1080",
        "device_id": "original-device",
        "fingerprint": {"user_agent": "raw-UA", "timezone_offset": -540},
        "prepare_candidate": lambda: "durable-new-password",
        "before_dispatch": lambda: None, "wait_for_otp": lambda **kwargs: "123456",
        "timeout_seconds": 5,
    }
    values.update(overrides)
    return bridge.run_password_reset_protocol(path, **values), trace


def test_candidate_and_dispatch_callbacks_precede_their_ack(tmp_path, monkeypatch):
    events = []
    result, trace = _call(
        tmp_path, monkeypatch,
        checkpoint=lambda: events.append("checkpoint"),
        prepare_candidate=lambda: events.append("candidate-persisted") or "durable-new-password",
        before_dispatch=lambda: events.append("lease-and-started"),
    )
    frames = [json.loads(line) for line in trace.read_text().splitlines()]
    assert [frame["type"] for frame in frames] == [
        "start", "password_commit_response", "password_dispatch_response",
    ]
    assert events.index("candidate-persisted") < events.index("lease-and-started")
    assert events[events.index("candidate-persisted") - 1] == "checkpoint"
    assert events[events.index("lease-and-started") - 1] == "checkpoint"
    assert result["reset_accepted"] is True
    assert "durable-new-password" not in json.dumps(result)
    assert "candidate" not in result


def test_failed_dispatch_fence_propagates_original_and_never_allows_native(tmp_path, monkeypatch):
    class LeaseLost(RuntimeError):
        pass

    failure = LeaseLost("lease lost")

    def fail():
        raise failure

    with pytest.raises(LeaseLost) as caught:
        _call(tmp_path, monkeypatch, before_dispatch=fail)
    assert caught.value is failure
    trace = [json.loads(line) for line in (tmp_path / "trace.jsonl").read_text().splitlines()]
    assert [frame["type"] for frame in trace] == ["start", "password_commit_response"]
    assert not getattr(caught.value, "mutation_submitted", False)
    assert not getattr(caught.value, "request_unknown", False)


def test_wrong_identity_never_receives_a_candidate(tmp_path, monkeypatch):
    monkeypatch.setenv("RESET_MODE", "wrong-email")
    called = []
    with pytest.raises(bridge.SentinelRsResultInvalid):
        _call(tmp_path, monkeypatch, prepare_candidate=lambda: called.append(True))
    assert called == []
    trace = [json.loads(line) for line in (tmp_path / "trace.jsonl").read_text().splitlines()]
    assert [frame["type"] for frame in trace] == ["start"]


def test_native_exit_after_allowed_dispatch_is_unknown(tmp_path, monkeypatch):
    monkeypatch.setenv("RESET_MODE", "exit-after-dispatch")
    result, _ = _call(tmp_path, monkeypatch)
    assert result["ok"] is False
    assert result["mutation_submitted"] is True
    assert result["action_dispatched"] is True
    assert result["request_unknown"] is True
    assert result["cause_code"] == "sentinel_rs_reset_result_missing"
    assert "durable-new-password" not in json.dumps(result)


@pytest.mark.parametrize("mode", ["empty-request-id", "duplicate-request-id", "dispatch-before-commit"])
def test_malformed_or_reordered_fence_never_receives_dispatch_ack(tmp_path, monkeypatch, mode):
    monkeypatch.setenv("RESET_MODE", mode)
    with pytest.raises(bridge.SentinelRsResultInvalid):
        _call(tmp_path, monkeypatch)
    frames = [json.loads(line) for line in (tmp_path / "trace.jsonl").read_text().splitlines()]
    assert "password_dispatch_response" not in [frame["type"] for frame in frames]


def test_cancellation_after_dispatch_keeps_original_exception_and_unknown(tmp_path, monkeypatch):
    monkeypatch.setenv("RESET_MODE", "cancel-after-dispatch")
    allowed = []
    error = RuntimeError("execution cancelled")

    def checkpoint():
        if allowed:
            raise error

    with pytest.raises(RuntimeError) as caught:
        _call(tmp_path, monkeypatch, checkpoint=checkpoint, before_dispatch=lambda: allowed.append(True))
    assert caught.value is error
    assert error.mutation_submitted is True
    assert error.action_dispatched is True
    assert error.request_unknown is True


def test_otp_callback_receives_the_native_send_anchor(tmp_path, monkeypatch):
    monkeypatch.setenv("RESET_MODE", "otp")
    anchors = []
    result, _ = _call(
        tmp_path, monkeypatch, wait_for_otp=lambda after_ts: anchors.append(after_ts) or "123456",
    )
    assert result["ok"] is True
    assert anchors == [1700000000.0]


def test_native_success_without_python_fences_is_rejected(tmp_path, monkeypatch):
    monkeypatch.setenv("RESET_MODE", "success-without-fences")
    with pytest.raises(bridge.SentinelRsResultInvalid, match="fence"):
        _call(tmp_path, monkeypatch)


def test_otp_timeout_allows_native_bounded_resend(tmp_path, monkeypatch):
    monkeypatch.setenv("RESET_MODE", "otp-timeout-retry")
    calls = []

    class OtpTimeout(RuntimeError):
        code = "password_reset_otp_timeout"

    def wait(after_ts):
        calls.append(after_ts)
        if len(calls) == 1:
            raise OtpTimeout("no new mail")
        return "123456"

    result, _ = _call(tmp_path, monkeypatch, wait_for_otp=wait)
    assert result["ok"] is True
    assert calls == [1700000000.0, 1700000020.0]
