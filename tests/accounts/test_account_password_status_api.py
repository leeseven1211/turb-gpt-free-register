# -*- coding: utf-8 -*-
"""账号列表区分本地密码与已记录的远端密码结果。"""
from tests.support_pg import PostgresTestCase
from webui.app import create_app
from tests.storage_support import record_fixtures


class AccountPasswordStatusApiTests(PostgresTestCase):
    def setUp(self):
        self.client = create_app(auth_code="password-status-test").test_client()
        self.headers = {"X-Auth-Code": "password-status-test"}

    def test_password_change_filter_matches_historical_errors_in_list_and_polling(self):
        samples = {
            "protocol": {"last_auth_error_code": "password_change_required", "last_password_auth_status": "verified"},
            "roxy": {"live_check_error": "Roxy PasswordPageError: OpenAI 要求修改密码后重新登录", "last_password_auth_status": "skipped"},
            "reset": {"last_auth_error_code": "password_reset_required"},
            "explicit": {"last_password_auth_status": "change_required"},
            "fixed": {"last_password_auth_status": "verified", "last_auth_error_code": "", "live_check_error": "password_change_required"},
            "other": {"last_password_auth_status": "rejected", "last_auth_error_code": "password_rejected"},
        }
        ids = {name: record_fixtures.create_account({
            "email": f"{name}@example.test", "extra_json": {"account_password": "private-password"}, **fields,
        }) for name, fields in samples.items()}
        expected = {ids[name] for name in ("protocol", "roxy", "reset", "explicit")}
        for endpoint in ("/api/accounts", "/api/accounts/plan-check-status"):
            with self.subTest(endpoint=endpoint):
                response = self.client.get(endpoint, query_string={"paged": 1, "password": "change_required"}, headers=self.headers)
                self.assertEqual(200, response.status_code)
                result = response.get_json()
                self.assertEqual(expected, {row["id"] for row in result["items"]})
                self.assertTrue(all(row["last_password_auth_status"] == "change_required" for row in result["items"]))
                self.assertNotIn("private-password", response.get_data(as_text=True))
        result = self.client.get("/api/accounts?paged=1", headers=self.headers).get_json()
        self.assertEqual(4, next(row["count"] for row in result["facets"]["password"] if row["value"] == "change_required"))
        self.assertEqual(6, next(row["count"] for row in result["facets"]["password"] if row["value"] == "has"))
        saved = self.client.get("/api/accounts?paged=1&password=has", headers=self.headers).get_json()
        self.assertEqual(set(ids.values()), {row["id"] for row in saved["items"]})

    def test_refresh_records_requirement_until_password_is_verified(self):
        from core.storage.accounts.lifecycle import update_account_liveness

        account_id = record_fixtures.create_account({"email": "refresh@example.test"})
        update_account_liveness(account_id, {"ok": False, "error_code": "password_change_required", "error": "远端要求改密", "password_auth_status": "skipped"})
        self.assertEqual("change_required", record_fixtures.snapshot_account(account_id).get("last_password_auth_status"))
        update_account_liveness(account_id, {"ok": False, "error": "network_error", "password_auth_status": "unknown"})
        self.assertEqual("change_required", record_fixtures.snapshot_account(account_id).get("last_password_auth_status"))
        update_account_liveness(account_id, {"ok": True, "password_auth_status": "verified"})
        row = record_fixtures.snapshot_account(account_id)
        self.assertEqual("verified", row.get("last_password_auth_status"))
        self.assertEqual("", row.get("last_auth_error_code"))

    def test_list_returns_recorded_password_result_without_credentials(self):
        account_id = record_fixtures.create_account({
            "email": "recorded-password@example.test",
            "extra_json": {"account_password": "private-password"},
            "last_password_auth_status": "verified", "live_check_status": "failed",
            "live_check_error": "email_otp_failed", "last_auth_method": "password_email_otp",
        })
        response = self.client.get("/api/accounts?paged=1", headers=self.headers)
        self.assertEqual(200, response.status_code)
        account = next(row for row in response.get_json()["items"] if row["id"] == account_id)
        self.assertTrue(account["has_account_password"])
        self.assertEqual("verified", account.get("last_password_auth_status"))
        self.assertEqual("failed", account["live_check_status"])
        self.assertFalse(account["has_access_token"])
        self.assertNotIn("extra_json", account)
        self.assertNotIn("private-password", response.get_data(as_text=True))

    def test_legacy_saved_password_and_token_do_not_create_a_remote_result(self):
        account_id = record_fixtures.create_account({
            "email": "legacy-password@example.test",
            "extra_json": {"account_password": "private-password"},
            "access_token": "private-token", "last_auth_method": "password",
        })
        response = self.client.get("/api/accounts?paged=1", headers=self.headers)
        self.assertEqual(200, response.status_code)
        account = next(row for row in response.get_json()["items"] if row["id"] == account_id)
        self.assertTrue(account["has_account_password"])
        self.assertTrue(account["has_access_token"])
        self.assertNotIn("last_password_auth_status", account)
        self.assertNotIn("private-password", response.get_data(as_text=True))
        self.assertNotIn("private-token", response.get_data(as_text=True))
