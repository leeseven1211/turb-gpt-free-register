# -*- coding: utf-8 -*-
"""检查手动导入的接口回执和单账号资料读取。"""
from unittest import TestCase
from unittest.mock import patch

import psycopg
from psycopg_pool import PoolTimeout

from core.storage.accounts import manual_import
from core.storage.runtime_config import RuntimeConfigStoreError
from webui.app import create_app


class AccountManualImportApiTests(TestCase):
    def setUp(self):
        self.client = create_app(auth_code="import-test").test_client()
        self.headers = {"X-Auth-Code": "import-test"}
        self.url = "/api/accounts/import"

    @patch("webui.routes.accounts.manual_import.import_accounts")
    def test_rejects_unauthenticated_and_empty_requests_before_storage(self, command):
        self.assertEqual(self.client.post(self.url, json={"text": "row"}).status_code, 401)
        for data in ([], {}, {"text": False}, {"text": " \r\n"}):
            with self.subTest(data=data):
                response = self.client.post(self.url, headers=self.headers, json=data)
                self.assertEqual(response.status_code, 400)
                self.assertFalse(response.get_json()["ok"])
        command.assert_not_called()

    @patch("webui.routes.accounts.manual_import.import_accounts")
    def test_forwards_exact_input_and_returns_original_line_numbers(self, command):
        text = "\nexample@example.test---- password ----placeholder\n"
        receipt = {
            "imported_count": 0, "duplicate_count": 1, "invalid_count": 0,
            "rows": [{"line": 2, "status": "duplicate", "reason": "账号已存在"}],
        }
        command.return_value = receipt
        response = self.client.post(self.url, headers=self.headers, json={"text": text})
        command.assert_called_once_with(text)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"ok": True, **receipt})

    @patch("webui.routes.accounts.manual_import.import_accounts")
    def test_storage_failures_return_classified_errors_without_private_values(self, command):
        for exc, code in (
            (psycopg.OperationalError("private-example-value"), "account_import_database_error"),
            (RuntimeConfigStoreError("encryption_key_missing"), "encryption_key_missing"),
        ):
            with self.subTest(code=code):
                command.side_effect = exc
                response = self.client.post(self.url, headers=self.headers, json={"text": "private-example-value"})
                self.assertEqual(response.status_code, 503)
                self.assertEqual(response.get_json()["code"], code)
                self.assertNotIn("private-example-value", response.get_data(as_text=True))

    @patch("webui.routes.accounts.manual_import.restore_account_credentials", create=True)
    def test_restore_import_credentials_accepts_empty_body_and_returns_only_receipt(self, command):
        url = "/api/accounts/7/import-credentials/restore"
        receipt = {
            "id": 7,
            "updated": True,
            "restored_fields": ["password", "totp_secret"],
            "has_account_password": True,
            "totp_enabled": True,
        }
        command.return_value = receipt
        self.assertEqual(self.client.post(url).status_code, 401)
        command.assert_not_called()
        for body in ({}, {"json": {}}):
            with self.subTest(body=body):
                response = self.client.post(url, headers=self.headers, **body)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.get_json(), {"ok": True, **receipt})
                command.assert_called_with(7)

    @patch("webui.routes.accounts.manual_import.restore_account_credentials", create=True)
    def test_restore_import_credentials_rejects_body_values_before_storage(self, command):
        url = "/api/accounts/7/import-credentials/restore"
        for body in (
            {"json": {"password": "private-example-value"}},
            {"json": []},
            {"json": False},
            {"data": "null", "content_type": "application/json"},
            {"data": "{", "content_type": "application/json"},
            {"data": "private-example-value"},
        ):
            with self.subTest(body=body):
                response = self.client.post(url, headers=self.headers, **body)
                self.assertEqual(response.status_code, 400)
                self.assertFalse(response.get_json()["ok"])
                self.assertNotIn("private-example-value", response.get_data(as_text=True))
        command.assert_not_called()

    @patch("webui.routes.accounts.manual_import.restore_account_credentials", create=True)
    def test_restore_import_credentials_maps_classified_storage_errors(self, command):
        url = "/api/accounts/7/import-credentials/restore"
        for exc, status, code in (
            (manual_import.ImportCredentialsError("account_not_found", "账号不存在", status=404),
             404, "account_not_found"),
            (manual_import.ImportCredentialsError("import_identity_mismatch", "导入资料与当前账号不匹配"),
             409, "import_identity_mismatch"),
            (manual_import.ImportCredentialsError("import_account_metadata_invalid", "账号元数据异常"),
             409, "import_account_metadata_invalid"),
            (psycopg.OperationalError("private-example-value"), 503, "account_import_database_error"),
            (PoolTimeout("private-example-value"), 503, "account_import_database_error"),
            (RuntimeConfigStoreError("encryption_key_missing"), 503, "encryption_key_missing"),
        ):
            with self.subTest(code=code):
                command.side_effect = exc
                response = self.client.post(url, headers=self.headers)
                self.assertEqual(response.status_code, status)
                self.assertEqual(response.get_json()["code"], code)
                self.assertFalse(response.get_json()["ok"])
                self.assertNotIn("private-example-value", response.get_data(as_text=True))

    @patch("webui.routes.accounts.manual_import.read_import_materials")
    @patch("webui.routes.accounts.db.get_account", return_value={"id": 7, "email": "changed@example.test"})
    def test_single_copy_uses_original_imported_email_and_optional_fourth_field(self, _get_account, read):
        url = "/api/accounts/7/secret?field=manual_import_line"
        self.assertEqual(self.client.get(url).status_code, 401)
        read.assert_not_called()
        for code_url in ("", "https://example.test/mail"):
            with self.subTest(has_url=bool(code_url)):
                read.return_value = dict(email="original@example.test", password="value", totp_secret="seed", code_url=code_url)
                response = self.client.get(url, headers=self.headers)
                expected = "original@example.test----value----seed"
                if code_url:
                    expected += "----" + code_url
                self.assertEqual(response.get_json()["value"], expected)
                self.assertTrue(response.cache_control.no_store)
                read.assert_called_with(7)
