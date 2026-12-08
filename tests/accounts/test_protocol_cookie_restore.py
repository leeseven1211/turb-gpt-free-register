"""恢复刷新会话时保留 Cookie 的主机边界，全部请求只在内存中组装。"""
from http.cookiejar import CookieJar, DefaultCookiePolicy
from types import SimpleNamespace
import unittest
from urllib.request import Request

from core.accounts.liveness.protocol import v3


class ProtocolCookieRestoreTests(unittest.TestCase):
    def setUp(self):
        # 默认 Netscape 兼容策略会把 host-only Cookie 发给子域；这里按严格
        # 主机策略核对恢复标志，确保测试能检出 domain_specified 被错误放宽。
        self.jar = CookieJar(policy=DefaultCookiePolicy(
            strict_ns_domain=DefaultCookiePolicy.DomainStrictNonDomain,
        ))
        self.session = SimpleNamespace(session=SimpleNamespace(cookies=self.jar))

    def restore(self, **changes):
        cookie = {"name": "fixture-auth", "value": "fixture-value", "domain": "auth.openai.com",
                  "path": "/", "secure": True, **changes}
        v3._restore_cookies(self.session, {"cookies": [cookie]})
        return next(iter(self.jar))

    def cookie_header(self, host):
        request = Request(f"https://{host}/api/accounts/authorize")
        self.jar.add_cookie_header(request)
        return request.get_header("Cookie")

    def snapshot(self):
        self.session.device_id = "fixture-device"
        self.session.browser_profile = {}
        return v3._cookie_payload(self.session, {"user": {}, "account": {}})

    def native_records(self, container):
        from core.network.wreq_transport import WreqHttpSession

        session = WreqHttpSession()
        try:
            session.cookies = container
            saved = session._native_jar().get_all()
            return [
                [
                    "." + cookie.domain.lstrip(".") if cookie.domain else "auth.openai.com",
                    "TRUE" if cookie.domain else "FALSE",
                    str(cookie.path or "/"),
                    "TRUE" if cookie.secure else "FALSE",
                    "0",
                    cookie.name,
                    cookie.value,
                ]
                for cookie in saved
            ]
        finally:
            session.close()

    def native_scope(self, container):
        records = self.native_records(container)
        self.assertEqual(1, len(records))
        return records[0][:2]

    def test_host_only_cookie_is_sent_to_the_exact_host_but_not_a_subdomain(self):
        cookie = self.restore(host_only=True)
        self.assertEqual("fixture-auth=fixture-value", self.cookie_header("auth.openai.com"))
        self.assertIsNone(self.cookie_header("child.auth.openai.com"))
        self.assertIsNone(self.cookie_header("api.openai.com"))
        self.assertFalse(cookie.domain_specified)
        self.assertFalse(cookie.domain_initial_dot)

    def test_host_only_cookie_with_a_leading_dot_is_restored_as_an_exact_host(self):
        cookie = self.restore(host_only=True, domain=".AUTH.OpenAI.com")
        self.assertEqual("auth.openai.com", cookie.domain)
        self.assertEqual("fixture-auth=fixture-value", self.cookie_header("auth.openai.com"))
        self.assertIsNone(self.cookie_header("child.auth.openai.com"))
        self.assertFalse(cookie.domain_specified)
        self.assertFalse(cookie.domain_initial_dot)

    def test_restored_host_only_cookie_reaches_native_wreq_without_subdomain_scope(self):
        from core.network.wreq_transport import Cookies

        container = Cookies()
        self.jar = container.jar
        self.session.session.cookies = container
        self.restore(host_only=True, domain=".auth.openai.com")
        self.assertEqual(["auth.openai.com", "FALSE"], self.native_scope(container))

    def test_host_only_scope_survives_restore_snapshot_restore_and_native_wreq_export(self):
        from core.network.wreq_transport import Cookies

        self.restore(host_only=True)
        payload = self.snapshot()
        self.jar.clear()
        v3._restore_cookies(self.session, payload)
        self.assertEqual("fixture-auth=fixture-value", self.cookie_header("auth.openai.com"))
        self.assertIsNone(self.cookie_header("child.auth.openai.com"))
        container = Cookies()
        for cookie in self.jar:
            container.jar.set_cookie(cookie)
        self.assertEqual(["auth.openai.com", "FALSE"], self.native_scope(container))

    def test_domain_cookie_without_a_leading_dot_stays_a_domain_cookie_after_snapshot(self):
        self.restore(host_only=False)
        payload = self.snapshot()
        self.jar.clear()
        v3._restore_cookies(self.session, payload)
        self.assertTrue(next(iter(self.jar)).domain_specified)
        self.assertEqual("fixture-auth=fixture-value", self.cookie_header("child.auth.openai.com"))

    def test_same_name_path_host_and_domain_cookies_keep_both_scopes_after_snapshot_roundtrip(self):
        from core.network.wreq_transport import Cookies

        cookies = [
            {"name": "fixture-auth", "value": "domain-value", "domain": "auth.openai.com",
             "path": "/", "secure": True, "host_only": False},
            {"name": "fixture-auth", "value": "host-value", "domain": "auth.openai.com",
             "path": "/", "secure": True, "host_only": True},
        ]
        for reverse in (False, True):
            with self.subTest(reverse=reverse):
                self.jar.clear()
                v3._restore_cookies(self.session, {"cookies": list(reversed(cookies)) if reverse else cookies})
                for roundtrip in (False, True):
                    with self.subTest(roundtrip=roundtrip):
                        if roundtrip:
                            payload = self.snapshot()
                            self.jar.clear()
                            v3._restore_cookies(self.session, payload)
                        self.assertEqual(2, len(self.jar))
                        self.assertEqual(
                            ["fixture-auth=domain-value", "fixture-auth=host-value"],
                            sorted(self.cookie_header("auth.openai.com").split("; ")),
                        )
                        self.assertEqual("fixture-auth=domain-value", self.cookie_header("child.auth.openai.com"))
                        self.assertIsNone(self.cookie_header("api.openai.com"))
                        container = Cookies()
                        for cookie in self.jar:
                            container.jar.set_cookie(cookie)
                        self.assertEqual({
                            (".auth.openai.com", "TRUE", "fixture-auth", "domain-value"),
                            ("auth.openai.com", "FALSE", "fixture-auth", "host-value"),
                        }, {(line[0], line[1], line[5], line[6]) for line in self.native_records(container)})

    def test_legacy_container_without_a_boolean_scope_attribute_keeps_old_domain_semantics(self):
        for scope in ({}, {"domain_specified": "false"}, {"domain_specified": 0}):
            with self.subTest(scope=scope):
                cookie = SimpleNamespace(
                    name="fixture-auth", value="fixture-value", domain="auth.openai.com",
                    path="/", secure=True, expires=None, **scope,
                )
                self.session.session.cookies = [cookie]
                payload = self.snapshot()
                self.session.session.cookies = self.jar
                self.jar.clear()
                v3._restore_cookies(self.session, payload)
                self.assertEqual("fixture-auth=fixture-value", self.cookie_header("child.auth.openai.com"))

    def test_old_payload_and_explicit_domain_cookie_keep_subdomain_delivery(self):
        for changes in ({}, {"domain": ".auth.openai.com"}, {"host_only": False}):
            with self.subTest(changes=changes):
                self.jar.clear()
                cookie = self.restore(**changes)
                self.assertTrue(cookie.domain_specified)
                if not changes:
                    self.assertEqual("auth.openai.com", cookie.domain)
                    self.assertFalse(cookie.domain_initial_dot)
                self.assertEqual("fixture-auth=fixture-value", self.cookie_header("auth.openai.com"))
                self.assertEqual("fixture-auth=fixture-value", self.cookie_header("child.auth.openai.com"))
                self.assertIsNone(self.cookie_header("api.openai.com"))

    def test_invalid_host_only_flags_and_untrusted_domains_are_not_restored(self):
        cases = (
            {"host_only": "true"}, {"host_only": 1}, {"host_only": None}, {"host_only": {}},
            {"host_only": True, "domain": ".openai.com"},
            {"host_only": True, "domain": "auth.openai.com.evil.example"},
            {"host_only": True, "domain": "evil.example"},
        )
        for changes in cases:
            with self.subTest(changes=changes):
                self.jar.clear()
                with self.assertRaises(ValueError):
                    self.restore(**changes)
                self.assertEqual([], list(self.jar))
