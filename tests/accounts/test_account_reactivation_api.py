# -*- coding: utf-8 -*-
"""显式解封入口只解除本地停用，不绕过认证或宣称凭证有效。"""
from unittest import TestCase
from unittest.mock import patch

from core.integrations.sub2api import manual_upload
from core.operations import task_gateway
from core.storage import codex
from tests.support_pg import PostgresTestCase
from webui.app import create_app
from tests.storage_support import record_fixtures


class AccountReactivationApiTests(TestCase):
    def setUp(self):
        self.client = create_app(auth_code="test-auth").test_client()
        self.headers = {"X-Auth-Code": "test-auth"}
        self.url = "/api/accounts/7/restore"
        self.payload = {"reason": "已收到 OpenAI 恢复访问通知"}

    def test_restore_requires_authentication(self):
        response = self.client.post(self.url, json=self.payload)
        self.assertEqual(401, response.status_code)

    def test_restore_requires_explicit_nonempty_reason(self):
        for payload in ({}, {"reason": " "}, {"reason": True}, {"reason": "解" * 301}, []):
            with self.subTest(payload=payload), patch(
                "webui.routes.accounts.db.restore_account_after_deactivation", create=True,
            ) as restore:
                response = self.client.post(self.url, json=payload, headers=self.headers)
                self.assertEqual(400, response.status_code)
                restore.assert_not_called()

    def test_restore_uses_dedicated_storage_command(self):
        with patch(
            "webui.routes.accounts.db.restore_account_after_deactivation",
            return_value=True, create=True,
        ) as restore:
            response = self.client.post(self.url, json=self.payload, headers=self.headers)
        self.assertEqual(200, response.status_code)
        self.assertTrue(response.get_json()["ok"])
        self.assertIn("重新验证", response.get_json()["message"])
        restore.assert_called_once_with(7, reason=self.payload["reason"])

    def test_missing_account_is_not_reported_as_restored(self):
        with patch(
            "webui.routes.accounts.db.restore_account_after_deactivation",
            return_value=False, create=True,
        ):
            response = self.client.post(self.url, json=self.payload, headers=self.headers)
        self.assertEqual(404, response.status_code)
        self.assertFalse(response.get_json()["ok"])

    def test_busy_account_returns_conflict(self):
        with patch(
            "webui.routes.accounts.db.restore_account_after_deactivation",
            side_effect=ValueError("该账号仍有操作进行中，请稍后重试"), create=True,
        ):
            response = self.client.post(self.url, json=self.payload, headers=self.headers)
        self.assertEqual(409, response.status_code)
        self.assertIn("操作进行中", response.get_json()["error"])

class RestoredCredentialUploadTests(PostgresTestCase):
    def test_restored_credential_requires_reauthorization_before_upload(self):
        email = "restored@example.test"
        filename = f"codex-{email}-free.json"
        account_id, = record_fixtures.seed_accounts([{
            "email": email, "account_status": "deactivated", "codex_status": "deactivated",
        }])
        codex.save_codex_credential_record(filename, {"email": email, "access_token": "fixture"})
        client = create_app(auth_code="test-auth").test_client()
        headers = {"X-Auth-Code": "test-auth"}
        restored = client.post(
            f"/api/accounts/{account_id}/restore", json={"reason": "已恢复访问"}, headers=headers,
        )
        self.assertEqual(200, restored.status_code, restored.get_json())
        with (
            patch("webui.routes.account_routes.integrations._feature_unavailable", return_value=None),
            patch.object(manual_upload.client, "configured_backend_identity", return_value="fixture"),
            patch.object(manual_upload.client, "upload_configured_codex_oauth_credential") as upload,
            patch.object(task_gateway, "notify_dispatch") as dispatch,
        ):
            response = client.post(
                "/api/codex/upload-sub2-bulk", json={"filenames": [filename]}, headers=headers,
            )
        self.assertEqual(202, response.status_code)
        result = response.get_json()
        self.assertEqual(0, result["queued_count"])
        self.assertEqual(0, result["uploaded_count"])
        self.assertEqual(0, result["failed_count"])
        self.assertEqual(1, result["skipped_count"])
        skipped, = result["skipped"]
        self.assertEqual(filename, skipped["filename"])
        self.assertEqual("reauthorization_required", skipped["reason_code"])
        self.assertIn("重新授权", skipped["reason"])
        dispatch.assert_not_called()
        upload.assert_not_called()
