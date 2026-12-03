"""链动浏览器取凭据仅访问目标站点，并先核验商户身份。"""
from __future__ import annotations

import json
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from flask import Flask

from core.sales import browser_auth
from core.sales.errors import SalesError
from webui.auth import init_auth, register_auth_routes
from webui.routes.sales import create_sales_blueprint
from webui.runtime import WebUIContext


SHOP = {"id": 1, "name": "链动小铺", "platform": "liandong", "owner_id": "local",
        "token_env": "SALES_LIANDONG_TOKEN", "base_url": "https://wzyp.cn",
        "external_shop_id": "fixture-merchant"}


class ChromeTokenTests(unittest.TestCase):
    def read(self, result):
        with patch.object(browser_auth.sys, "platform", "darwin"), patch.object(
            browser_auth.subprocess, "run", return_value=result,
        ) as run:
            value = browser_auth.read_chrome_tokens(["https://wzyp.cn"])
        return value, run

    def test_reads_only_requested_origins_without_launching_a_browser_or_a_shell(self):
        value, run = self.read(SimpleNamespace(returncode=0, stdout=json.dumps([
            {"origin": "https://wzyp.cn", "tokens": ["fixture-token"]},
        ]), stderr=""))
        self.assertEqual([{"origin": "https://wzyp.cn", "tokens": ["fixture-token"]}], value)
        arguments, options = run.call_args
        self.assertEqual(["/usr/bin/osascript", "-"], arguments[0])
        self.assertFalse(options.get("shell", False))
        self.assertIn('if not running then return "[]"', options["input"])
        self.assertIn("location.origin", options["input"])
        self.assertIn("merchant-token", options["input"])
        self.assertIn("auth-token", options["input"])
        self.assertLessEqual(options["timeout"], 20)

    def test_browser_errors_are_classified_without_exposing_raw_output(self):
        for stderr, expected in (
            ("Not authorized to send Apple events (-1743) fixture-secret", "sales_browser_permission_denied"),
            ("JavaScript through AppleScript is turned off. (12) fixture-secret", "sales_browser_permission_denied"),
            ("Application isn't running (-600) fixture-secret", "sales_browser_unavailable"),
        ):
            with self.subTest(expected=expected), self.assertRaises(SalesError) as caught:
                self.read(SimpleNamespace(returncode=1, stdout="fixture-secret", stderr=stderr))
            self.assertEqual(expected, caught.exception.code)
            self.assertNotIn("fixture-secret", str(caught.exception))

    def test_no_target_page_bad_response_timeout_and_unsupported_system_are_distinct(self):
        for output, expected in (("[]", "sales_browser_tab_missing"), ("bad-json", "sales_browser_response_invalid")):
            with self.subTest(output=output), self.assertRaises(SalesError) as caught:
                self.read(SimpleNamespace(returncode=0, stdout=output, stderr=""))
            self.assertEqual(expected, caught.exception.code)
        with patch.object(browser_auth.sys, "platform", "darwin"), patch.object(
            browser_auth.subprocess, "run", side_effect=subprocess.TimeoutExpired("osascript", 15),
        ), self.assertRaises(SalesError) as caught:
            browser_auth.read_chrome_tokens(["https://wzyp.cn"])
        self.assertEqual("sales_browser_timeout", caught.exception.code)
        with patch.object(browser_auth.sys, "platform", "linux"), patch.object(
            browser_auth.subprocess, "run", side_effect=AssertionError("远端不可读取本机 Chrome"),
        ), self.assertRaises(SalesError) as caught:
            browser_auth.read_chrome_tokens(["https://wzyp.cn"])
        self.assertEqual("sales_browser_unsupported", caught.exception.code)


class BrowserMerchantTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(browser_auth.service, "require_executor", return_value="local"))
        self.enterContext(patch.object(browser_auth.store, "list_shops", return_value=[dict(SHOP)]))

    def test_rejects_stale_tokens_then_returns_verified_merchant_without_persisting(self):
        def adapter(shop, *, token):
            if token == "stale-token":
                raise SalesError("shop_auth_invalid", "链动鉴权无效", 401)
            self.assertEqual("fresh-token", token)
            self.assertEqual(SHOP["base_url"], shop["base_url"])
            return SimpleNamespace(check=lambda: {"external_shop_id": "fixture-merchant"})

        with patch.object(browser_auth, "read_chrome_tokens", return_value=[
            {"origin": "https://wzyp.cn", "tokens": ["stale-token", "fresh-token", "fresh-token"]},
        ]), patch.object(browser_auth, "LiandongAdapter", side_effect=adapter), patch.object(
            browser_auth.store, "patch_shop", side_effect=AssertionError("获取按钮不保存配置或业务状态"),
        ):
            result = browser_auth.get_browser_token()
        self.assertEqual("fresh-token", result["token"])
        self.assertEqual("fixture-merchant", result["merchant_id"])

    def test_wrong_origin_or_missing_token_never_sends_authentication(self):
        for rows in ([{"origin": "https://wzyp.cn.evil.test", "tokens": ["private-token"]}],
                     [{"origin": "https://wzyp.cn", "tokens": []}]):
            with self.subTest(rows=rows), patch.object(browser_auth, "read_chrome_tokens", return_value=rows), \
                    patch.object(browser_auth, "LiandongAdapter", side_effect=AssertionError("不发送无效候选")), \
                    self.assertRaises(SalesError) as caught:
                browser_auth.get_browser_token()
            self.assertEqual("sales_browser_token_missing", caught.exception.code)

    def test_existing_store_cannot_be_rebound_to_a_different_browser_merchant(self):
        with patch.object(browser_auth, "read_chrome_tokens", return_value=[
            {"origin": "https://wzyp.cn", "tokens": ["another-merchant-token"]},
        ]), patch.object(browser_auth, "LiandongAdapter", return_value=SimpleNamespace(
            check=lambda: {"external_shop_id": "another-merchant"},
        )), self.assertRaises(SalesError) as caught:
            browser_auth.get_browser_token()
        self.assertEqual("shop_identity_mismatch", caught.exception.code)

    def test_shared_default_key_across_distinct_sites_is_ambiguous_even_when_ids_match(self):
        other = {**SHOP, "id": 2, "base_url": "https://another.example.test", "name": "另一个站点"}
        with patch.object(browser_auth.store, "list_shops", return_value=[dict(SHOP), other]), patch.object(
            browser_auth, "read_chrome_tokens", return_value=[
                {"origin": "https://another.example.test", "tokens": ["another-site-token"]},
            ],
        ), patch.object(browser_auth, "LiandongAdapter", return_value=SimpleNamespace(
            check=lambda: {"external_shop_id": "fixture-merchant"},
        )), self.assertRaises(SalesError) as caught:
            browser_auth.get_browser_token()
        self.assertEqual("sales_browser_multiple_accounts", caught.exception.code)


class BrowserTokenApiTests(unittest.TestCase):
    def setUp(self):
        app = Flask(__name__)
        init_auth(app, auth_code="fixture-auth")
        register_auth_routes(app)
        app.register_blueprint(create_sales_blueprint(WebUIContext(app=app, logger=app.logger)))
        self.client = app.test_client()
        self.headers = {"X-Auth-Code": "fixture-auth"}

    def test_requires_login_and_empty_explicit_post_returns_uncached_token(self):
        with patch.object(browser_auth, "get_browser_token", return_value={
            "token": "fixture-private-token", "merchant_id": "fixture-merchant", "shop_name": "链动小铺",
        }) as fetch:
            self.assertEqual(401, self.client.post("/api/sales/browser-token", json={}).status_code)
            self.assertEqual(405, self.client.get("/api/sales/browser-token", headers=self.headers).status_code)
            result = self.client.post("/api/sales/browser-token", headers=self.headers, json={})
        self.assertEqual(1, fetch.call_count)
        self.assertEqual(200, result.status_code)
        self.assertEqual("fixture-private-token", result.json["token"])
        self.assertIn("no-store", result.headers["Cache-Control"])

    def test_request_cannot_supply_a_script_target_url_or_credentials(self):
        with patch.object(browser_auth, "get_browser_token", side_effect=AssertionError("无效请求不能读浏览器")):
            for body in ({"url": "https://other.example.test"}, {"script": "private-script"}, {"token": "private-token"}):
                result = self.client.post("/api/sales/browser-token", headers=self.headers, json=body)
                self.assertEqual(400, result.status_code)
                self.assertNotIn("private-", result.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
