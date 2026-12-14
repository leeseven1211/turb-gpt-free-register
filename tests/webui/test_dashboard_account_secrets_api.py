# -*- coding: utf-8 -*-
from pathlib import Path
from unittest.mock import patch

import pyotp
from tests.support_pg import PostgresTestCase
from tests.webui.dashboard_api_fixture import DashboardApiFixture


from tests.storage_support import ancillary_record_facts

class DashboardAccountSecretsApiTests(DashboardApiFixture, PostgresTestCase):
    @patch("webui.app.db.get_account", return_value={
        "id": 1,
        "email": "target@example.com",
        "extra_json": '{"account_password":"Account123!abcd"}',
    })
    def test_account_password_is_only_returned_by_secret_endpoint(self, _get_account):
        response = self.client.get(
            "/api/accounts/1/secret?field=account_password",
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["value"], "Account123!abcd")

    @patch("webui.routes.accounts.db.get_account_chatgpt_session", return_value={
        "accessToken": "session-at",
        "user": {"email": "target@example.com"},
    })
    @patch("webui.routes.accounts.db.get_account", return_value={
        "id": 1,
        "email": "target@example.com",
    })
    def test_chatgpt_session_is_returned_as_formatted_json_by_secret_endpoint(
        self, _get_account, _get_session
    ):
        response = self.client.get(
            "/api/accounts/1/secret?field=chatgpt_session",
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json()["value"],
            '{\n  "accessToken": "session-at",\n  "user": {\n    "email": "target@example.com"\n  }\n}',
        )
        _get_session.assert_called_once_with(1)

    def test_account_copy_line_includes_openai_password_and_totp_secret(self):
        ancillary_record_facts.seed_accounts([
            {
                "email": "target@example.com",
                "original_email_line": "mail@example.com----mail-password----client-id----refresh-token",
                "access_token": "access-token",
                "totp_secret": "JBSWY3DPEHPK3PXP",
                "extra_json": '{"account_password":"Account123!abcd"}',
            },
        ])

        response = self.client.get(
            "/api/accounts/1/secret?field=copy_line",
            headers=self.headers,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json()["value"],
            "mail@example.com----mail-password----client-id----refresh-token"
            "----access-token----Account123!abcd----JBSWY3DPEHPK3PXP",
        )

    @patch("webui.app.db.get_account", return_value={
        "id": 1,
        "email": "target@example.com",
        "extra_json": (
            '{"registration_password":"Signup123!",'
            '"login_password":"Login456!"}'
        ),
    })
    def test_legacy_password_fields_are_read_as_one_account_password(self, _get_account):
        response = self.client.get(
            "/api/accounts/1/secret?field=account_password",
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["value"], "Login456!")

    @patch("webui.app.db.get_account", return_value={
        "id": 1,
        "email": "target@example.com",
        "totp_secret": "JBSWY3DPEHPK3PXP",
    })
    def test_account_totp_secret_is_only_returned_by_secret_endpoint(self, _get_account):
        response = self.client.get(
            "/api/accounts/1/secret?field=totp_secret",
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["value"], "JBSWY3DPEHPK3PXP")

    @patch("webui.app.time.time", return_value=1710000010)
    @patch("webui.app.db.get_account", return_value={
        "id": 1,
        "email": "target@example.com",
        "totp_secret": "JBSWY3DPEHPK3PXP",
    })
    def test_current_totp_code_endpoint_returns_code_without_secret(self, _get_account, _time):
        response = self.client.get(
            "/api/accounts/1/totp-code",
            headers=self.headers,
        )
        payload = response.get_json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(payload["code"], pyotp.TOTP("JBSWY3DPEHPK3PXP").at(1710000010))
        self.assertEqual(payload["remaining_seconds"], 20)
        self.assertNotIn("secret", payload)

    def test_modern_totp_action_fetches_and_copies_code_in_one_click(self):
        response = self.client.get("/", headers=self.headers)
        html = self._modern_page_source(response)
        self.assertIn('data-account-totp-copy="${esc(r.id)}"', html)
        self.assertIn('title="获取并复制当前 6 位 TOTP 验证码"', html)
        self.assertNotIn('data-account-copy-secret="totp_secret"', html)
        self.assertNotIn('title="复制 2FA 密钥（不是当前 6 位验证码）"', html)
        # actions.test.ts executes the exact TOTP endpoint, clipboard call,
        # remaining-seconds feedback and failure handling via the Vue contract.
        self.assertIn("window.AccountsPage.invokeAction('account-totp-copy', context, btn)", html)
        self.assertNotIn('data-account-totp-value', html)
        self.assertNotIn('data-account-totp-ttl', html)
        self.assertNotIn('data-account-totp-code="${esc(r.id)}"', html)
        self.assertNotIn("请先查询验证码", html)

    def test_account_interface_exposes_chatgpt_session_copy_action(self):
        source = self._modern_page_source(self.client.get("/", headers=self.headers))
        self.assertIn('data-account-copy-secret="chatgpt_session"', source)
        self.assertIn('title="复制已保存的浏览器 session JSON">复制 Session</button>', source)
        # Vue actions.test.ts 覆盖按需读取 session 和复制到剪贴板。
        actions = Path(__file__).resolve().parents[2] / "frontend/src/features/accounts/actions.ts"
        self.assertIn("chatgpt_session: 'ChatGPT session 已复制'", actions.read_text(encoding="utf-8"))
