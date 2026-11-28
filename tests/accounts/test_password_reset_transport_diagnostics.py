"""改密请求异常只在私有文件保留原文，公共诊断使用有限结构。"""
from __future__ import annotations

import json
import stat
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest


def test_native_loopback_request_error_keeps_private_trace_and_safe_public_facts(tmp_path, monkeypatch):
    import wreq

    from core.accounts.password_setup import transport_diagnostics as diagnostic
    from core.kernels.protocol.protocol_oss_2.upstream.http_client_wreq import WreqSession
    from core.operations.run_log import stage_context

    monkeypatch.setattr(diagnostic, "_artifact_root", lambda: tmp_path)
    received = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            received.append(self.rfile.read(int(self.headers.get("Content-Length") or 0)))
            self.connection.close()

        def log_message(self, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    session = WreqSession(proxy="", impersonate="Chrome152", retries=0)
    url = f"http://127.0.0.1:{server.server_port}/private-path?auth_page=private-page"
    try:
        with stage_context("password_reset", task_id=51, run_id=52):
            try:
                session.post(
                    url, headers={"OpenAI-Auth-Page": "private-page", "content-type": "application/json"},
                    data="{}", allow_redirects=False,
                )
            except wreq.exceptions.RequestError as error:
                public = diagnostic.capture_reset_request_error(
                    error, method="POST", endpoint="password_reset_send_otp",
                )
            else:
                pytest.fail("回环服务器断开响应后应产生真实原生请求异常")
    finally:
        session.close()
        server.shutdown()
        server.server_close()

    assert received == [b"{}"]
    assert public["method"] == "POST"
    assert public["endpoint"] == "password_reset_send_otp"
    assert public["exception_type"] == "RequestError"
    assert public["exception_module"] == "exceptions"
    assert public["native_wreq_error"] is True
    assert public["native_category"] == "request"
    assert public["native_source"] == "incomplete_message"
    assert public["private_artifact_written"] is True
    assert public["causes"] == []
    files = list(tmp_path.glob("*.json"))
    assert len(files) == 1
    assert stat.S_IMODE(files[0].stat().st_mode) == 0o600
    private = json.loads(files[0].read_text())
    assert private["task_id"] == 51 and private["run_id"] == 52
    assert url in private["exception_text"]
    assert "RequestError" in private["traceback"]
    assert "session.post" in private["traceback"]
    encoded = json.dumps(public)
    for secret in ("private-path", "private-page", "127.0.0.1", str(tmp_path), files[0].name):
        assert secret not in encoded


def test_native_source_marker_in_untrusted_text_does_not_invent_a_cause(tmp_path, monkeypatch):
    import wreq

    from core.accounts.password_setup import transport_diagnostics as diagnostic

    monkeypatch.setattr(diagnostic, "_artifact_root", lambda: tmp_path)
    error = wreq.exceptions.RequestError(
        "private-url?value=source: Some(netty::Error(IncompleteMessage))&password=private-password"
    )
    public = diagnostic.capture_reset_request_error(
        error, method="POST", endpoint="password_reset_send_otp",
    )
    assert public["native_wreq_error"] is True
    assert public["native_category"] == "request"
    assert public["native_source"] == "not_observed"
    assert "private-" not in json.dumps(public)
    assert "private-password" in next(tmp_path.glob("*.json")).read_text()


def test_artifact_failure_never_replaces_error_or_copies_its_message(monkeypatch):
    from core.accounts.password_setup import transport_diagnostics as diagnostic

    error = RuntimeError("private-original-message")

    def fail_write(*_args, **_kwargs):
        raise OSError("private-writer-error")

    monkeypatch.setattr(diagnostic, "_write_private_artifact", fail_write)
    public = diagnostic.capture_reset_request_error(
        error, method="POST", endpoint="password_reset_send_otp",
    )
    assert public["private_artifact_written"] is False
    assert error.args == ("private-original-message",)
    assert "private-" not in json.dumps(public)


def test_spoofed_native_name_and_unrelated_context_are_not_promoted(tmp_path, monkeypatch):
    from core.accounts.password_setup import transport_diagnostics as diagnostic

    monkeypatch.setattr(diagnostic, "_artifact_root", lambda: tmp_path)
    fake_type = type("RequestError", (RuntimeError,), {"__module__": "exceptions"})
    error = fake_type("private-native-spoof")
    error.__context__ = TimeoutError("private-old-timeout")
    public = diagnostic.capture_reset_request_error(
        error, method="private-method", endpoint="private-endpoint",
    )
    assert public["method"] == "unknown" and public["endpoint"] == "unknown"
    assert public["native_wreq_error"] is False
    assert public["native_category"] == "not_observed"
    assert public["native_source"] == "not_observed"
    assert public["exception_type"] == "other"
    assert public["exception_module"] == "other"
    assert public["causes"] == []
    assert "private-" not in json.dumps(public)


def test_explicit_cause_chain_is_bounded_and_keeps_only_fixed_types(tmp_path, monkeypatch):
    import wreq

    from core.accounts.password_setup import transport_diagnostics as diagnostic

    monkeypatch.setattr(diagnostic, "_artifact_root", lambda: tmp_path)
    error = RuntimeError("private-wrapper")
    current = error
    for _index in range(8):
        child = wreq.exceptions.TimeoutError("private-timeout")
        current.__cause__ = child
        current = child
    current.__cause__ = error
    public = diagnostic.capture_reset_request_error(
        error, method="POST", endpoint="password_reset_send_otp",
    )
    assert public["native_wreq_error"] is True
    assert public["native_category"] == "timeout"
    assert len(public["causes"]) == 3
    assert all(item["exception_type"] == "TimeoutError" for item in public["causes"])
    assert public["cause_chain_truncated"] is True
    assert "private-" not in json.dumps(public)
