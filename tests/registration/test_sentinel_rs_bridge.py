"""Rust 内核桥接只接受进程写回的可核验账号事实。"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from core.kernels.rust.sentinel_rs.bridge import (
    BridgeRequest,
    SentinelRsFailed,
    SentinelRsResultInvalid,
    run_registration,
)
from tests.storage_support import sentinel_rs_bridge_native as native_fixture


def _request(tmp_path: Path, binary: Path, **overrides) -> BridgeRequest:
    values = dict(
        email="fixture@example.test",
        proxy="socks5h://127.0.0.1:1080",
        code_url="http://mail.invalid/code/token",
        binary=binary,
        workdir=tmp_path / "run",
        timeout_seconds=60,
        log_level="info",
    )
    values.update(overrides)
    (tmp_path / "run").mkdir(exist_ok=True)
    return BridgeRequest(**values)


def test_bridge_reads_only_the_verified_account_row(tmp_path):
    binary = native_fixture.binary(tmp_path)
    stages = []
    account = run_registration(
        _request(tmp_path, binary),
        on_progress=lambda stage, state, detail: stages.append(stage),
    )
    assert account.email == "fixture@example.test"
    assert account.password == "secret-password"
    assert account.access_token == "header.payload.signature"
    assert account.cookies == "a=b; c=d"
    assert list(dict.fromkeys(stages))[:3] == ["authenticate", "login_password", "email_otp"]


def test_bridge_rejects_a_missing_access_token(tmp_path, monkeypatch):
    binary = native_fixture.binary(tmp_path)
    monkeypatch.setenv("FAKE_NO_TOKEN", "1")
    with pytest.raises(SentinelRsResultInvalid, match="Access Token"):
        run_registration(_request(tmp_path, binary))


def test_bridge_rejects_a_non_registered_status(tmp_path, monkeypatch):
    binary = native_fixture.binary(tmp_path)
    monkeypatch.setenv("FAKE_STATUS", "registered_no_token")
    with pytest.raises(SentinelRsResultInvalid, match="registered_no_token"):
        run_registration(_request(tmp_path, binary))


def test_bridge_reports_nonzero_exit_without_leaking_secrets(tmp_path):
    binary = native_fixture.failing_binary(tmp_path)
    with pytest.raises(SentinelRsFailed) as caught:
        run_registration(_request(tmp_path, binary))
    assert caught.value.exit_code == 3
    assert "topsecret" not in str(caught.value.diagnostics)
    assert "abc123" not in str(caught.value.diagnostics)


def test_read_accounts_returns_password_before_otp(tmp_path):
    from core.kernels.rust.sentinel_rs.bridge import read_accounts

    db_path = native_fixture.pending_database(tmp_path / "accounts.db")
    rows = read_accounts(db_path)
    assert [row.email for row in rows] == ["fixture@example.test"]
    assert rows[0].password == "pending-pass"
    assert rows[0].status == "pending_otp"
    assert read_accounts(tmp_path / "missing.db") == []


def test_failed_kernel_saves_generated_password_as_candidate(tmp_path, monkeypatch):
    from core.kernels.rust import sentinel_rs as kernel
    from core.kernels.rust.sentinel_rs.bridge import SentinelRsFailed
    from core.registration import checkpoints

    workdir = tmp_path / "run"
    workdir.mkdir()
    native_fixture.pending_database(workdir / "accounts.db")
    calls = []

    def fake_save(**kwargs):
        calls.append(kwargs)
        return {"account_id": 1, "state": kwargs["state"]}

    monkeypatch.setattr(checkpoints, "save_protocol_password_checkpoint", fake_save)
    exc = SentinelRsFailed("sentinel-rs 退出码 1", exit_code=1)
    kernel._salvage_kernel_account(
        exc,
        workdir=workdir,
        email="fixture@example.test",
        proxy="socks5h://127.0.0.1:1080",
        email_source="generic_api",
    )
    assert [call["password"] for call in calls] == ["pending-pass"]
    assert calls[0]["state"] == "confirmed"
    assert calls[0]["email_source"] == "generic_api"
    assert exc.password_salvaged is True
    assert exc.kernel_account_status == "pending_otp"


def test_failed_kernel_without_a_row_does_not_fake_a_password(tmp_path, monkeypatch):
    from core.kernels.rust import sentinel_rs as kernel
    from core.kernels.rust.sentinel_rs.bridge import SentinelRsFailed
    from core.registration import checkpoints

    workdir = tmp_path / "run"
    workdir.mkdir()
    calls = []
    monkeypatch.setattr(
        checkpoints,
        "save_protocol_password_checkpoint",
        lambda **kwargs: calls.append(kwargs),
    )
    exc = SentinelRsFailed("sentinel-rs 超时", exit_code=None)
    kernel._salvage_kernel_account(
        exc,
        workdir=workdir,
        email="fixture@example.test",
        proxy="socks5h://127.0.0.1:1080",
        email_source="generic_api",
    )
    assert calls == []
    assert not hasattr(exc, "password_salvaged")
