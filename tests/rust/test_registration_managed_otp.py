"""The managed Butler mailbox stays with Python during native registration."""
from __future__ import annotations

import stat
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import pytest

from core.kernels.rust import sentinel_rs
from core.kernels.rust.sentinel_rs import bridge
from tests.support_pg import PostgresTestCase


_PROTOCOL_CHILD = r'''#!/usr/bin/env python3
import json, os, sqlite3, sys
from urllib.parse import urlsplit
def emit(kind,data):
    print(json.dumps({"v":1,"type":kind,"data":data}),flush=True)
def recv():
    value=json.loads(sys.stdin.readline())
    with open(os.environ["MANAGED_OTP_TRACE"],"a") as trace:
        trace.write(value["type"]+"\n")
    return value
assert os.environ["SENTINEL_PROTOCOL"] == "1"
line=open(os.environ["REG_MAIL_EMAIL_FILE"]).read().strip()
email,code_url=line.split("----",1)
parsed=urlsplit(code_url)
assert parsed.scheme == "https" and parsed.hostname == "127.0.0.1" and parsed.port == 1
assert parsed.path == "/managed-otp"
# In protocol mode the URL is parsed as pool metadata, never fetched.
emit("ready",{"v":1,"capabilities":["checkpoint","landing","session","bootstrap","plan_check","totp_checkpoint","core_checkpoint","plan_slot"]})
assert recv()["type"] == "start"
emit("checkpoint_prepare",{"email":email,"password":"fixture-native-password","challenge_id":"candidate-1"})
assert recv()["data"]["persisted"] is True
emit("submission",{"endpoint":"user/register","receipt":"confirmed"})
mode=os.environ.get("MANAGED_OTP_MODE","")
target = "other@example.test" if mode == "wrong-email" else "" if mode == "missing-email" else email
anchor = float("nan") if mode == "nan-anchor" else 0 if mode == "zero-anchor" else 1700000000
emit("otp_request",{"email":target,"after_ts":anchor,"challenge_id":"otp-1"})
otp=recv()
assert otp["type"] == "otp_response" and otp["data"]["status"] == "ok"
assert otp["data"]["code"] == "123456"
db=sys.argv[sys.argv.index("--db")+1]
with sqlite3.connect(db) as con:
    con.execute("CREATE TABLE accounts(id INTEGER,email TEXT,password TEXT,access_token TEXT,totp_secret TEXT,cookies TEXT,status TEXT)")
    con.execute("INSERT INTO accounts VALUES(1,?,'fixture-native-password','fixture-at','','','registered')",(email,))
'''


def _invoke(*, source, binary="/bin/false"):
    session = SimpleNamespace(
        proxy="socks5h://127.0.0.1:1080", device_id="python-postprocess",
        session=SimpleNamespace(cookies=SimpleNamespace(set=lambda *a, **kw: None)),
    )
    with mock.patch("core.registration.service.snapshot_progress_thread_context", return_value={}), \
        mock.patch("core.registration.service.adopt_progress_thread_context"), \
        mock.patch("core.registration.service.report_job_progress"), \
        mock.patch("core.registration.service.check_stop_requested"), \
        mock.patch("core.registration.service.registration_fact_context", return_value={}), \
        mock.patch("core.registration.checkpoints.save_protocol_password_checkpoint", return_value={"account_id": 7}) as saved, \
        mock.patch.object(bridge, "resolve_binary", return_value=Path(binary)), \
        mock.patch.object(sentinel_rs, "_session_info", return_value={"accessToken": "fixture-at"}):
        result = sentinel_rs._run_sentinel_rs_flow(
            session, email="fixture@example.test", name="Fixture", birthday="2000-01-01",
            otp_code=None, email_source=source, existing_password=None,
            existing_totp_secret=None, options={"twofa_enabled": False},
        )
    return result, saved


@pytest.mark.parametrize("protocol", ["0", "1"])
def test_managed_butler_uses_real_protocol_child_and_python_provider(tmp_path, monkeypatch, protocol):
    binary = tmp_path / "native-protocol-child"
    binary.write_text(_PROTOCOL_CHILD)
    binary.chmod(binary.stat().st_mode | stat.S_IXUSR)
    trace = tmp_path / "protocol-events"
    monkeypatch.setenv("MANAGED_OTP_TRACE", str(trace))
    monkeypatch.setenv("SENTINEL_PROTOCOL", protocol)
    calls = []
    with mock.patch("core.db.get_generic_api_email_by_email", side_effect=AssertionError("Butler must not read generic inbox")), \
        mock.patch("core.email.provider.wait_for_otp", side_effect=lambda email, **kw: calls.append((email, kw)) or "123456"):
        result, saved = _invoke(source="email_butler", binary=binary)
    assert result["access_token"] == "fixture-at"
    assert [item[1]["email_source"] for item in calls] == ["email_butler"]
    assert calls[0][1]["after_ts"] == 1700000000.0
    assert all(call.kwargs["email_source"] == "email_butler" for call in saved.call_args_list)
    assert trace.read_text().splitlines() == ["start", "checkpoint_ack", "otp_response"]


@pytest.mark.parametrize("source,protocol", [("unknown_source", "0"), ("unknown_source", "1")])
def test_unsupported_source_is_a_structured_capability_failure(monkeypatch, source, protocol):
    monkeypatch.setenv("SENTINEL_PROTOCOL", protocol)
    with mock.patch.object(bridge.subprocess, "Popen") as launch:
        with pytest.raises(RuntimeError) as caught:
            _invoke(source=source)
    assert getattr(caught.value, "cause_code", "") == "sentinel_rs_email_source_unsupported"
    launch.assert_not_called()


def test_unsupported_source_survives_registration_error_sanitization():
    from core.registration.errors import _safe_protocol_registration_error

    error = bridge.SentinelRsEmailSourceUnsupported("untrusted source detail")
    rendered = _safe_protocol_registration_error(error, error.cause_code)
    assert rendered.startswith("sentinel_rs_email_source_unsupported:")
    assert "untrusted source detail" not in rendered


@pytest.mark.parametrize("protocol", ["0", "1"])
def test_generic_api_keeps_its_real_code_url_and_mailbox_route(monkeypatch, protocol):
    monkeypatch.setenv("SENTINEL_PROTOCOL", protocol)
    account = bridge.BridgeAccount(
        email="fixture@example.test", password="fixture-password",
        access_token="fixture-at", totp_secret="", cookies="", status="registered",
    )
    captured = {}

    def registration(request, **kwargs):
        captured.update(request=request, hooks=kwargs["protocol_hooks"])
        return account

    with mock.patch("core.db.get_generic_api_email_by_email", return_value={
        "code_url": "https://mailbox.invalid/actual-code-route",
    }), mock.patch.object(bridge, "run_registration", side_effect=registration):
        result, _ = _invoke(source="generic_api")
    assert result["access_token"] == "fixture-at"
    assert captured["request"].code_url == "https://mailbox.invalid/actual-code-route"
    assert captured["hooks"]["email_source"] == "generic_api"


@pytest.mark.parametrize("mode", ["wrong-email", "missing-email", "nan-anchor", "zero-anchor"])
def test_managed_otp_rejects_mismatched_identity_or_invalid_time_before_provider(tmp_path, monkeypatch, mode):
    binary = tmp_path / "native-protocol-child"
    binary.write_text(_PROTOCOL_CHILD)
    binary.chmod(binary.stat().st_mode | stat.S_IXUSR)
    trace = tmp_path / "protocol-events"
    monkeypatch.setenv("MANAGED_OTP_TRACE", str(trace))
    monkeypatch.setenv("MANAGED_OTP_MODE", mode)
    monkeypatch.setenv("SENTINEL_PROTOCOL", "1")
    with mock.patch("core.email.provider.wait_for_otp", return_value="123456") as wait:
        with pytest.raises(bridge.SentinelRsResultInvalid):
            _invoke(source="email_butler", binary=binary)
    wait.assert_not_called()
    assert "otp_response" not in trace.read_text().splitlines()


class ManagedOtpAuthContextTests(PostgresTestCase):
    def _child(self):
        directory = Path(tempfile.mkdtemp(prefix="turb-managed-otp-test-"))
        info = directory.stat()
        self.addCleanup(
            sentinel_rs._cleanup_registration_workdir, directory, (info.st_dev, info.st_ino),
        )
        binary = directory / "native-protocol-child"
        binary.write_text(_PROTOCOL_CHILD)
        binary.chmod(binary.stat().st_mode | stat.S_IXUSR)
        return binary, directory / "protocol-events"

    def test_real_provider_keeps_email_auth_context_and_records_candidate(self):
        from core.auth import email_guard as guard
        from core.storage.email import address_allocations
        from config import email as email_config

        binary, trace = self._child()
        seen = []

        def mailbox_adapter(email, **kwargs):
            current = guard.current_session()
            seen.append(current)
            assert current is session
            guard.observe_candidate("butler-fixture-message", {"recipient": email})
            return "123456"

        with mock.patch.dict("os.environ", {
            "SENTINEL_PROTOCOL": "1", "MANAGED_OTP_TRACE": str(trace),
        }), mock.patch.object(guard, "_binding", return_value={"id": None}), \
            mock.patch.object(guard, "_owner", return_value=("auth_execution", "fixture", None)), \
            mock.patch.object(email_config, "USE_EMAIL_SERVICE", True), \
            mock.patch("core.email.derivation.find_binding", return_value=None), \
            mock.patch("core.email.email_butler.client.fetch_latest_otp", side_effect=mailbox_adapter):
            with guard.email_auth_session("fixture@example.test") as session:
                result, _ = _invoke(source="email_butler", binary=binary)
                assert result["access_token"] == "fixture-at"
                stored = address_allocations.get_otp_request(session.row["id"])
                assert stored["candidate_message_key"] == "butler-fixture-message"
                assert stored["submission_state"] == "offered"
                session.set_result({"ok": True})
        assert seen and seen[0] is session
        assert trace.read_text().splitlines()[-1] == "otp_response"

    def test_invalidated_fence_drops_candidate_without_sending_otp(self):
        from core.auth import email_guard as guard
        from core.storage.email import address_allocations
        from config import email as email_config

        binary, trace = self._child()

        def mailbox_adapter(email, **kwargs):
            address_allocations.finish_otp_request(
                session.row["id"], state="expired", **session._fence(),
            )
            return "123456"

        with mock.patch.dict("os.environ", {
            "SENTINEL_PROTOCOL": "1", "MANAGED_OTP_TRACE": str(trace),
        }), mock.patch.object(guard, "_binding", return_value={"id": None}), \
            mock.patch.object(guard, "_owner", return_value=("auth_execution", "fixture", None)), \
            mock.patch.object(email_config, "USE_EMAIL_SERVICE", True), \
            mock.patch("core.email.derivation.find_binding", return_value=None), \
            mock.patch("core.email.email_butler.client.fetch_latest_otp", side_effect=mailbox_adapter):
            with pytest.raises(address_allocations.StaleOtpFence):
                with guard.email_auth_session("fixture@example.test") as session:
                    _invoke(source="email_butler", binary=binary)
        assert "otp_response" not in trace.read_text().splitlines()
        assert "123456" not in trace.read_text()
