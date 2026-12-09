# -*- coding: utf-8 -*-
"""统一 wreq 传输层契约测试（全部在本地回环 HTTP 服务与内存中验证）。"""
from __future__ import annotations

from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from queue import Queue
from threading import Event, Thread
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import wreq

from core.network.wreq_transport import (
    WreqCookies,
    WreqHttpSession,
    is_impersonate_supported,
    is_wreq_proxy_error,
    is_wreq_transport_error,
    resolve_wreq_emulation,
    supported_impersonate_names,
    synthetic_curl_code,
)


class WreqEmulationAndErrorMappingTests(unittest.TestCase):
    def test_emulation_resolution_and_support_probes(self):
        supported = supported_impersonate_names()
        self.assertIn("chrome152", supported)
        self.assertIn("chrome149", supported)
        self.assertIn("chrome146", supported)
        self.assertTrue(is_impersonate_supported("chrome152"))
        self.assertTrue(is_impersonate_supported("Chrome152"))
        self.assertTrue(is_impersonate_supported("chrome"))
        self.assertFalse(is_impersonate_supported("chrome999"))

        emulation, resolved = resolve_wreq_emulation("chrome999")
        self.assertEqual(wreq.Emulation.Chrome154, emulation)
        self.assertEqual("chrome154", resolved)

        emulation_152, resolved_152 = resolve_wreq_emulation("chrome152")
        self.assertEqual(wreq.Emulation.Chrome152, emulation_152)
        self.assertEqual("chrome152", resolved_152)

    def test_wreq_exceptions_map_to_stable_synthetic_curl_codes(self):
        cases = (
            (wreq.exceptions.TimeoutError("request timed out"), 28),
            (wreq.exceptions.ProxyConnectionError("tunnel connect aborted"), 97),
            (wreq.exceptions.ProxyConnectionError("failed to resolve proxy host"), 5),
            (wreq.exceptions.TlsError("certificate verify failed: self signed"), 60),
            (wreq.exceptions.TlsError("handshake unexpected eof"), 35),
            (wreq.exceptions.ConnectionResetError("connection reset by peer"), 56),
            (wreq.exceptions.BodyError("unexpected eof in body"), 18),
            (wreq.exceptions.DecodingError("invalid gzip stream"), 18),
            (wreq.exceptions.ConnectionError("dns lookup failed"), 6),
            (wreq.exceptions.ConnectionError("connection refused"), 7),
        )
        for exc, expected_code in cases:
            with self.subTest(exc=type(exc).__name__, msg=str(exc)):
                self.assertTrue(is_wreq_transport_error(exc))
                self.assertEqual(expected_code, synthetic_curl_code(exc))
        self.assertTrue(is_wreq_proxy_error(wreq.exceptions.ProxyConnectionError("proxy error")))
        self.assertFalse(is_wreq_transport_error(ValueError("local value error")))
        self.assertIsNone(synthetic_curl_code(ValueError("local value error")))


class WreqHttpSessionLocalContractTests(unittest.TestCase):
    def test_params_form_json_headers_none_empty_post_and_redirects(self):
        recorded: Queue[dict] = Queue()

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path.startswith("/redirect"):
                    self.send_response(302)
                    self.send_header("Location", "/final")
                    self.send_header("Set-Cookie", "hop_cookie=hop_val; Path=/")
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header("Set-Cookie", "final_cookie=fin_val; Domain=127.0.0.1; Path=/")
                self.send_header("Content-Type", "application/json")
                payload = json.dumps({"path": self.path}).encode("utf-8")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def do_POST(self):
                length = int(self.headers.get("Content-Length", "0") or 0)
                body = self.rfile.read(length) if length else b""
                recorded.put({
                    "path": self.path,
                    "content_type": self.headers.get("Content-Type"),
                    "content_length": self.headers.get("Content-Length"),
                    "custom": self.headers.get("X-Custom"),
                    "body": body.decode("utf-8", "replace"),
                })
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"ok":true}')

            def log_message(self, *_args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            with WreqHttpSession(impersonate="chrome152", headers={"X-Custom": "from-session"}) as session:
                # 1. 重定向 + params + history + Set-Cookie 同步到 CookieJar
                resp = session.get(f"{base}/redirect", params={"a": "1", "b": ["x", "y"]})
                self.assertEqual(200, resp.status_code)
                self.assertEqual(1, resp.redirect_count)
                self.assertEqual("/final", resp.json()["path"])
                self.assertEqual("hop_val", session.cookies.get("hop_cookie"))
                self.assertEqual("fin_val", session.cookies.get("final_cookie"))
                jar_cookies = {c.name: c for c in session.cookies.jar}
                self.assertFalse(jar_cookies["hop_cookie"].domain_specified)
                self.assertTrue(jar_cookies["final_cookie"].domain_specified)

                # 2. 表单 data=dict
                resp_form = session.post(f"{base}/form", data={"k": "v"})
                self.assertEqual(200, resp_form.status_code)
                item = recorded.get(timeout=3)
                self.assertEqual("k=v", item["body"])
                self.assertIn("application/x-www-form-urlencoded", item["content_type"] or "")
                self.assertEqual("from-session", item["custom"])

                # 3. headers 显式传 None 删除头 + 空 POST 保留 Content-Length: 0 且不传 Content-Type
                resp_empty = session.post(
                    f"{base}/empty",
                    headers={"content-type": None, "x-custom": None},
                )
                self.assertEqual(200, resp_empty.status_code)
                item = recorded.get(timeout=3)
                self.assertEqual("", item["body"])
                self.assertEqual("0", item["content_length"])
                self.assertIsNone(item["content_type"])
                self.assertIsNone(item["custom"])

                # 4. 代理 socks5:// 自动规范化
                session.proxies = {"http": "socks5://127.0.0.1:1080", "https": "socks5://127.0.0.1:1080"}
                self.assertEqual("socks5h://127.0.0.1:1080", session._proxy_url)
        finally:
            server.shutdown()
            server.server_close()

    def test_cookies_container_supports_copy_and_host_only_roundtrip(self):
        cookies = WreqCookies()
        cookies.set("session_tok", "val1", domain=".chatgpt.com", path="/", secure=True, expires=4102444800)
        cookies.set("host_tok", "val2", domain="auth.openai.com", path="/")
        copied = cookies.copy()
        self.assertEqual("val1", copied.get("session_tok"))
        self.assertEqual("val2", copied.get("host_tok"))
        jar_map = {c.name: c for c in copied.jar}
        self.assertEqual(4102444800, jar_map["session_tok"].expires)
        self.assertTrue(jar_map["session_tok"].domain_initial_dot)


class WreqCookieDeletionLocalContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                cookies = SimpleCookie(self.headers.get("Cookie", ""))
                payload = json.dumps({key: item.value for key, item in cookies.items()}).encode("utf-8")
                self.send_response(302 if self.path == "/redirect-delete" else 200)
                if self.path == "/seed":
                    for name, value in (
                        ("state", "test-state"),
                        ("pkce", "test-pkce"),
                        ("auth-session-minimized", "test-auth"),
                        ("auth-session-minimized-checksum", "test-checksum"),
                    ):
                        self.send_header("Set-Cookie", f"{name}={value}; Path=/")
                elif self.path in ("/max-age-delete", "/expires-delete", "/redirect-delete"):
                    expiry = (
                        "Expires=Thu, 01 Jan 1970 00:00:00 GMT"
                        if self.path == "/expires-delete" else "Max-Age=0"
                    )
                    for name in ("auth-session-minimized", "auth-session-minimized-checksum"):
                        self.send_header("Set-Cookie", f"{name}=; Path=/; {expiry}")
                    if self.path == "/redirect-delete":
                        self.send_header("Location", "/final")
                        self.send_header("Set-Cookie", "hop_cookie=test-hop; Path=/")
                elif self.path == "/final":
                    self.send_header("Set-Cookie", "final_cookie=test-final; Path=/")
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *_args):
                pass

        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = Thread(target=cls.server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)

    def test_response_deletion_preserves_oauth_cookies_on_next_request(self):
        expected = {"state": "test-state", "pkce": "test-pkce"}
        for path in ("/max-age-delete", "/expires-delete"):
            with self.subTest(path=path), WreqHttpSession() as session:
                session.get(f"{self.base}/seed")
                response = session.get(f"{self.base}{path}")
                self.assertEqual("test-state", response.json()["state"])
                self.assertEqual(expected, session.cookies.get_dict())
                self.assertEqual(expected, session.get(f"{self.base}/echo").json())

    def test_redirect_deletion_preserves_existing_and_new_cookies_on_next_request(self):
        with WreqHttpSession() as session:
            session.get(f"{self.base}/seed")
            response = session.get(f"{self.base}/redirect-delete")
            self.assertEqual(1, response.redirect_count)
            self.assertEqual(
                {"state": "test-state", "pkce": "test-pkce", "hop_cookie": "test-hop"},
                response.json(),
            )
            expected = {
                "state": "test-state", "pkce": "test-pkce",
                "hop_cookie": "test-hop", "final_cookie": "test-final",
            }
            self.assertEqual(expected, session.cookies.get_dict())
            self.assertEqual(expected, session.get(f"{self.base}/echo").json())

    def test_explicit_cookie_deletion_updates_next_request(self):
        for action in ("clear_named", "set_none", "clear_all"):
            with self.subTest(action=action), WreqHttpSession() as session:
                session.get(f"{self.base}/seed")
                if action == "clear_all":
                    session.cookies.clear()
                    expected = {}
                else:
                    for name in ("auth-session-minimized", "auth-session-minimized-checksum"):
                        if action == "clear_named":
                            session.cookies.clear(domain="127.0.0.1", path="/", name=name)
                        else:
                            session.cookies.set(name, None)
                    expected = {"state": "test-state", "pkce": "test-pkce"}
                self.assertEqual(expected, session.cookies.get_dict())
                self.assertEqual(expected, session.get(f"{self.base}/echo").json())


class WreqProxyEnvironmentLocalContractTests(unittest.TestCase):
    def test_environment_proxy_is_opt_in_and_explicit_proxies_remain_effective(self):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                payload = json.dumps({"path": self.path}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *_args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        thread.start()
        proxy_url = f"http://127.0.0.1:{server.server_port}"
        proxy_environment = {key: proxy_url for key in (
            "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy",
        )}
        proxy_environment.update({"NO_PROXY": "", "no_proxy": ""})
        try:
            with patch.dict(os.environ, proxy_environment):
                with WreqHttpSession(trust_env=False) as session:
                    direct = session.get(f"{proxy_url}/direct", timeout=2)
                    self.assertEqual("/direct", direct.json()["path"])
                target = "http://wreq-review.invalid/explicit"
                with WreqHttpSession(trust_env=False, proxy=proxy_url) as session:
                    self.assertEqual(target, session.get(target, timeout=2).json()["path"])
                with WreqHttpSession(trust_env=False) as session:
                    self.assertEqual(target, session.get(
                        target, proxies={"http": proxy_url, "https": proxy_url}, timeout=2,
                    ).json()["path"])
                with WreqHttpSession(trust_env=True) as session:
                    self.assertEqual(target, session.get(target, timeout=2).json()["path"])
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)


class WreqHeaderConsumerLocalContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(429 if self.path == "/rate-limit" else 403)
                self.send_header("Content-Type", "application/json")
                self.send_header("Cf-Mitigated", "challenge")
                self.send_header("Cf-Ray", "0123456789abcdef-SJC")
                self.send_header("Retry-After", "120")
                self.send_header("Content-Length", "2")
                self.end_headers()
                self.wfile.write(b"{}")

            def version_string(self):
                return "cloudflare"

            def log_message(self, *_args):
                pass

        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = Thread(target=cls.server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)

    def test_response_diagnostics_preserve_wreq_response_headers(self):
        from core.network.response_diagnostics import safe_response_headers

        with WreqHttpSession() as session:
            response = session.get(f"{self.base}/challenge")
            self.assertEqual({
                "server": "cloudflare", "content-type": "application/json",
                "cf-mitigated": "challenge", "cf-ray": "0123456789abcdef-SJC", "retry-after": "120",
            }, safe_response_headers(response.headers))

    def test_twofa_error_preserves_header_only_challenge_and_retry_after(self):
        from core.kernels.protocol.local.twofa import _twofa_http_error

        with WreqHttpSession() as session:
            response = session.get(f"{self.base}/challenge")
            error = _twofa_http_error("reauth_otp_validate", response)
            self.assertTrue(error.challenge)
            self.assertEqual("120", error.retry_after)
            self.assertFalse(error.business_error)

    def test_anguang_rate_limit_preserves_wreq_retry_after(self):
        from core.extract_link.anguang.client import AnguangProvider
        from core.extract_link.contracts import ProviderHTTPError

        with WreqHttpSession() as session:
            def send(method, path, **kwargs):
                return session.request(method, f"{self.base}{path}", **kwargs)

            config = SimpleNamespace(api_base=self.base, timeout=2)
            provider = AnguangProvider(config, SimpleNamespace(request=send))
            with self.assertRaises(ProviderHTTPError) as caught:
                provider._request("GET", "/rate-limit", {
                    "api_base": self.base, "api_key": "synthetic-api-key",
                })
            self.assertEqual(120, getattr(caught.exception, "retry_after_seconds", None))


class WreqSseLocalContractTests(unittest.TestCase):
    def test_iter_lines_preserves_empty_records_with_custom_delimiter(self):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                payload = b"first||" if self.path == "/trailing" else b"first||second||||tail"
                self.send_response(200)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *_args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        thread.start()
        try:
            with WreqHttpSession() as session:
                response = session.get(f"http://127.0.0.1:{server.server_port}/records", stream=True)
                self.assertEqual(
                    [b"first", b"second", b"", b"tail"],
                    list(response.iter_lines(delimiter=b"||")),
                )
                response = session.get(f"http://127.0.0.1:{server.server_port}/records", stream=True)
                self.assertEqual(
                    ["first", "second", "", "tail"],
                    list(response.iter_lines(decode_unicode=True, delimiter="||")),
                )
                response = session.get(f"http://127.0.0.1:{server.server_port}/trailing", stream=True)
                self.assertEqual([b"first", b""], list(response.iter_lines(delimiter=b"||")))
                response = session.get(f"http://127.0.0.1:{server.server_port}/trailing", stream=True)
                self.assertEqual(["first", ""], list(response.iter_lines(decode_unicode=True, delimiter="||")))
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)

    def test_iter_lines_yields_split_sse_before_the_response_finishes(self):
        for decode_unicode in (False, True):
            with self.subTest(decode_unicode=decode_unicode):
                self._assert_streamed_sse_lines(decode_unicode)

    def _assert_streamed_sse_lines(self, decode_unicode):
        finish = Event()

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Transfer-Encoding", "chunked")
                self.send_header("Connection", "close")
                self.end_headers()
                message = "结果".encode("utf-8")
                for chunk in (b"event: res", b"ult\r", b"\ndata: ", message[:1], message[1:], b"\r\n\r\n"):
                    self.wfile.write(f"{len(chunk):x}\r\n".encode("ascii") + chunk + b"\r\n")
                    self.wfile.flush()
                finish.wait(timeout=5)
                self.wfile.write(b"4\r\ntail\r\n0\r\n\r\n")
                self.wfile.flush()

            def log_message(self, *_args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        thread.start()
        observed: Queue = Queue()

        def consume():
            try:
                with WreqHttpSession() as session:
                    response = session.get(f"http://127.0.0.1:{server.server_port}/events", stream=True, timeout=4)
                    for line in response.iter_lines(decode_unicode=decode_unicode):
                        observed.put(line)
            except Exception as exc:
                observed.put(exc)

        consumer = Thread(target=consume, daemon=True)
        consumer.start()
        try:
            self.assertEqual("event: result" if decode_unicode else b"event: result", observed.get(timeout=2))
            self.assertEqual("data: 结果" if decode_unicode else "data: 结果".encode("utf-8"), observed.get(timeout=2))
            self.assertEqual("" if decode_unicode else b"", observed.get(timeout=2))
            finish.set()
            self.assertEqual("tail" if decode_unicode else b"tail", observed.get(timeout=2))
        finally:
            finish.set()
            consumer.join(timeout=5)
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)
