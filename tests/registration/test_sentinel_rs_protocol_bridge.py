"""协议模式桥接：密码必须先落库（ack）才允许内核继续。"""

from __future__ import annotations

import json
import os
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
