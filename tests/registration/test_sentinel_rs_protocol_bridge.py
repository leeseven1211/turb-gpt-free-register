"""协议模式桥接：密码必须先落库（ack）才允许内核继续。"""

from __future__ import annotations

from pathlib import Path

import pytest

from core.kernels.rust.sentinel_rs.bridge import (
    BridgeRequest,
    SentinelRsFailed,
    run_registration_protocol,
)
from tests.storage_support import sentinel_rs_protocol_bridge_native as native_fixture


def _request(tmp_path: Path) -> BridgeRequest:
    (tmp_path / "run").mkdir(exist_ok=True)
    return BridgeRequest(
        email="fixture@example.test",
        proxy="socks5h://127.0.0.1:1080",
        code_url="http://mail.invalid/code/token",
        binary=native_fixture.binary(tmp_path),
        workdir=tmp_path / "run",
        timeout_seconds=60,
        log_level="info",
    )


def test_protocol_bridge_acks_password_before_registration(tmp_path, monkeypatch):
    monkeypatch.setenv("SENTINEL_PROTOCOL", "1")
    from core.email import provider as email_provider

    otp_calls = []
    monkeypatch.setattr(
        email_provider,
        "wait_for_otp",
        lambda address, after_ts, **kwargs: (otp_calls.append((address, after_ts)) or "123456"),
    )
    seen = []
    confirmed = []
    stages = []
    account = run_registration_protocol(
        _request(tmp_path),
        on_progress=lambda stage, state, detail: stages.append((stage, state)),
        hooks={
            "persist_password": lambda email, password: (
                seen.append((email, password)) or {"persisted": True, "attempt_id": 7}
            ),
            "confirm_password": lambda: confirmed.append(True),
            "email_source": "generic_api",
        },
    )
    assert otp_calls == [("fixture@example.test", 1700000000.0)]
    assert seen == [("fixture@example.test", "pw-from-kernel")]
    assert confirmed == [True]
    assert ("login_password", "failed") not in stages
    assert account.password == "pw-from-kernel"
    assert account.status == "registered"


def test_protocol_bridge_stops_when_password_is_not_persisted(tmp_path, monkeypatch):
    monkeypatch.setenv("SENTINEL_PROTOCOL", "1")
    with pytest.raises(SentinelRsFailed) as caught:
        run_registration_protocol(
            _request(tmp_path),
            hooks={"persist_password": lambda email, password: {"persisted": False}},
        )
    # 协议消息里的密码不能被写进诊断尾部。
    assert "pw-from-kernel" not in str(caught.value)
    assert "pw-from-kernel" not in str(caught.value.diagnostics)


@pytest.mark.parametrize(
    "caps, missing",
    [
        (["checkpoint", "landing"], "session"),
        (["checkpoint", "landing", "session"], "bootstrap"),
        (["checkpoint", "landing", "session", "bootstrap"], "totp_checkpoint"),
        (["checkpoint", "landing", "session", "bootstrap", "totp_checkpoint"], "plan_check"),
        (["checkpoint", "landing", "session", "bootstrap", "totp_checkpoint", "plan_check"], "core_checkpoint"),
        (["checkpoint", "landing", "session", "bootstrap", "totp_checkpoint", "plan_check", "core_checkpoint"], "plan_slot"),
    ],
)
def test_business_registration_rejects_old_binary_before_start(tmp_path, monkeypatch, caps, missing):
    from core.kernels.rust.sentinel_rs import bridge

    monkeypatch.setenv("SENTINEL_PROTOCOL", "0")
    request = _request(tmp_path)
    request.binary.write_text(
        "#!/usr/bin/env python3\nimport json, os, sys\n"
        "assert os.environ['SENTINEL_PROTOCOL'] == '1'\n"
        "assert os.environ['SENTINEL_REGISTRATION_CHECKPOINTS'] == '1'\n"
        f"print(json.dumps({{'v':1,'type':'ready','data':{{'v':1,'capabilities':{caps!r}}}}}), flush=True)\n"
        "sys.stdin.readline()\n"
    )
    sent = []
    monkeypatch.setattr(bridge, "_protocol_send", lambda stream, message: sent.append(message))
    with pytest.raises(bridge.SentinelRsUnavailable, match=missing) as caught:
        bridge.run_registration(
            request,
            protocol_hooks={"persist_core": lambda account: 1},
            env_overrides={"SENTINEL_ENABLE_BOOTSTRAP": "1", "SENTINEL_ENABLE_PLAN_CHECK": "1"},
        )
    assert caught.value.cause_code == "sentinel_rs_protocol_incompatible"
    assert sent == []


@pytest.mark.parametrize("version", [None, True, "1", 2])
def test_invalid_protocol_versions_do_not_start(version):
    from core.kernels.rust.sentinel_rs.registration_stream import RegistrationProtocolIncompatible, validate_ready

    with pytest.raises(RegistrationProtocolIncompatible, match="版本"):
        validate_ready({"v": 1, "data": {"v": version, "capabilities": ["checkpoint", "landing", "session"]}}, {})


def test_low_level_protocol_can_use_legacy_capabilities_but_business_requires_session():
    from core.kernels.rust.sentinel_rs.registration_stream import RegistrationProtocolIncompatible, validate_ready

    ready = {"v": 1, "data": {"capabilities": ["checkpoint", "landing"]}}
    validate_ready(ready, {}, business=False)
    with pytest.raises(RegistrationProtocolIncompatible, match="session"):
        validate_ready(ready, {}, business=True)


def test_minimal_protocol_progress_and_tail_are_delivered_on_owner_thread(tmp_path, monkeypatch):
    import threading

    from core.kernels.rust.sentinel_rs import bridge

    monkeypatch.delenv("SENTINEL_PROTOCOL", raising=False)
    monkeypatch.setenv("SENTINEL_REGISTRATION_CHECKPOINTS", "1")
    request = _request(tmp_path)
    request.binary.write_text(
        "#!/usr/bin/env python3\nimport json, os, sys\n"
        "assert os.environ['SENTINEL_REGISTRATION_CHECKPOINTS'] == '0'\n"
        "caps=['checkpoint','landing','session']\n"
        "print(json.dumps({'v':1,'type':'ready','data':{'v':1,'capabilities':caps}}), flush=True)\n"
        "assert json.loads(sys.stdin.readline())['type']=='start'\n"
        "print('[1/10]')\n"
        "print(json.dumps({'type':'progress','data':{'stage':'authenticate','state':'success'}}))\n"
        "print(json.dumps({'type':'session','data':{'device_id':'last-event'}}))\n"
    )
    account = bridge.BridgeAccount(request.email, "pw", "at", "", "", "registered")
    monkeypatch.setattr(bridge, "_read_account", lambda *args: account)
    owner = threading.get_ident()
    progress = []
    result = bridge.run_registration(
        request, enable_2fa=False, protocol_hooks={},
        env_overrides={"SENTINEL_ENABLE_BOOTSTRAP": "0", "SENTINEL_ENABLE_PLAN_CHECK": "0"},
        on_progress=lambda stage, state, detail: progress.append((threading.get_ident(), stage, state)),
    )
    assert result.native_device_id == "last-event"
    assert progress == [(owner, "authenticate", "running"), (owner, "authenticate", "success")]


def test_cli_without_hooks_still_uses_single_direction(tmp_path, monkeypatch):
    from core.kernels.rust.sentinel_rs import bridge

    monkeypatch.setenv("SENTINEL_PROTOCOL", "0")
    request = _request(tmp_path)
    request.binary.write_text(
        "#!/usr/bin/env python3\nimport os, sys\n"
        "assert os.environ['SENTINEL_PROTOCOL'] == '0'\n"
        "assert not sys.stdin.readline()\n"
    )
    expected = bridge.BridgeAccount(request.email, "pw", "at", "", "", "registered")
    monkeypatch.setattr(bridge, "_read_account", lambda *args: expected)
    assert bridge.run_registration(request) == expected


@pytest.mark.parametrize(("detail", "expected"), [
    ("HTTP 400，远端说明=The verification code is invalid.", "HTTP 400，远端说明=The verification code is invalid."),
    ("HTTP 400，远端说明=TLS handshake failed.", "HTTP 400，远端说明=TLS handshake failed."),
    ("HTTP 400，远端说明=otp 123456", "HTTP 400"),
    ("HTTP 400，远端说明=invalid_auth_step", "HTTP 400"),
])
def test_failed_registration_http_detail_stays_in_progress(tmp_path, detail, expected):
    request = _request(tmp_path)
    request.binary.write_text(
        "#!/usr/bin/env python3\nimport json, sys\n"
        "print(json.dumps({'v':1,'type':'ready','data':{'capabilities':['checkpoint','landing']}}), flush=True)\n"
        "assert json.loads(sys.stdin.readline())['type']=='start'\n"
        f"detail = {detail!r}\n"
        "print(json.dumps({'type':'progress','data':{'stage':'email_otp','state':'failed','detail':detail}}))\n"
        "print('[warmup] HTTP 503，远端说明=TLS handshake failed.')\n"
        "print('本次失败: email-otp/validate 失败: HTTP 400')\n"
        "raise SystemExit(1)\n"
    )
    progress = []
    with pytest.raises(SentinelRsFailed) as caught:
        run_registration_protocol(request, on_progress=lambda *args: progress.append(args))
    assert progress == [("email_otp", "failed", expected)]
    assert "HTTP 400" in caught.value.diagnostics
    assert detail not in caught.value.diagnostics
    assert "TLS handshake" not in caught.value.diagnostics
