"""CodexOauthMetadataTests：metadata 场景，沿用原测试类收集与夹具。"""
import json
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, patch
from core.codex import token_refresh_service as service
from core.storage.codex import repository as codex_repository
from tests.storage_support import codex_compatibility
from tests.storage_support import integration_private_facts


class CodexTokenRefreshMetadataCases:
    def test_reset_export_keeps_oauth_and_sub2_tracking(self):
        existing = {
            "filename": "codex-a@example.com-free.json",
            "exported_at": "2026-08-17T12:00:00",
            "exported_count": 2,
            "sub2_uploaded_count": 1,
            "oauth_refresh_error": "invalid_grant",
        }
        with patch.object(codex_repository, "_patch_codex", return_value=existing) as save:
            codex_compatibility.reset_codex_exported("codex-a@example.com-free.json")
        self.assertEqual(
            save.call_args.args,
            ("codex-a@example.com-free.json", {"exported_count": 0, "exported_at": None}),
        )


    def test_status_uses_expired_and_refresh_token_independently(self):
        now = datetime(2026, 8, 17, 12, 0, tzinfo=timezone.utc)
        with patch.object(service._cfg, "CODEX_TOKEN_REFRESH_BEFORE_HOURS", 24):
            valid = service.oauth_metadata({
                "access_token": "opaque",
                "refresh_token": "refresh",
                "expired": (now + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }, now=now)
            expiring = service.oauth_metadata({
                "access_token": "opaque",
                "refresh_token": "refresh",
                "expired": (now + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }, now=now)
            expired = service.oauth_metadata({
                "access_token": "opaque",
                "expired": (now - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }, now=now)

        self.assertEqual("valid", valid["oauth_status"])
        self.assertTrue(valid["oauth_refreshable"])
        self.assertEqual("expiring", expiring["oauth_status"])
        self.assertEqual("expired", expired["oauth_status"])
        self.assertFalse(expired["oauth_refreshable"])


    def test_invalidated_refresh_token_requires_reauthorization(self):
        self.assertTrue(
            service.refresh_error_requires_reauth(
                "refresh_token_invalidated: Your session has ended. Please log in again."
            )
        )
        self.assertTrue(service.refresh_error_requires_reauth("session has ended"))
        self.assertTrue(service.sub2api_status_requires_reauth(401))
        self.assertFalse(service.sub2api_status_requires_reauth(403))


    def test_restoration_requires_reauthorization_in_all_read_models_and_enqueue(self):
        error = "account_restored_reauth_required: 账号访问已恢复，Codex 凭证需重新授权"
        row = {
            "filename": "codex-restored@example.test-free.json",
            "email": "restored@example.test",
            "oauth_account_status": "active",
            "oauth_status": "reauth_required",
            "oauth_reauth_required": True,
            "oauth_refresh_error": error,
            "oauth_refreshable": True,
            "access_token_preview": "synthetic-access",
            "expired": "2099-01-01T00:00:00Z",
            "content": {
                "access_token": "synthetic-access",
                "refresh_token": "synthetic-refresh",
                "expired": "2099-01-01T00:00:00Z",
            },
        }
        self.assertTrue(service.refresh_error_requires_reauth(error))
        public = codex_compatibility.public_codex_row(row)
        compact = integration_private_facts.admin_repository_codex_item({**row, "data": row})
        for projected in (public, compact, service.decorate_row(row)):
            with self.subTest(model=projected):
                self.assertTrue(projected["oauth_reauth_required"])
        with patch.object(service.db, "get_codex_account", return_value=public):
            result = service.enqueue_refresh(filename=row["filename"])
        self.assertFalse(result["accepted"])
        self.assertEqual("reauth_required", result["error_code"])
        self.assertEqual("reauthorize", result["next_action"])


    def test_refresh_error_extracts_top_level_code(self):
        response = Mock(status_code=400)
        response.json.return_value = {
            "message": "Your session has ended. Please log in again.",
            "type": "invalid_request_error",
            "param": None,
            "code": "refresh_token_invalidated",
        }

        self.assertEqual(
            "refresh_token_invalidated: Your session has ended. Please log in again.",
            service._refresh_error(response),
        )


    def test_refresh_preserves_old_refresh_token_when_server_does_not_rotate_it(self):
        original = {
            "type": "codex",
            "email": "a@example.com",
            "access_token": "old-access",
            "refresh_token": "old-refresh",
            "expired": "2026-08-17T00:00:00Z",
        }
        persisted = dict(original)
        persisted.update({"access_token": "new-access", "refresh_token": "old-refresh"})
        with (
            patch.object(
                service.db,
                "read_codex_credential",
                side_effect=[
                    (json.dumps(original), "codex-a@example.com-free.json"),
                    (json.dumps(persisted), "codex-a@example.com-free.json"),
                ],
            ),
            patch.object(service, "_request_refresh", return_value={"access_token": "new-access", "expires_in": 3600}),
            patch.object(service.db, "write_codex_credential") as write,
            patch.object(service.db, "mark_codex_oauth_refresh") as mark,
        ):
            result = service.refresh_credential("codex-a@example.com-free.json")

        saved = write.call_args.args[1]
        self.assertEqual("new-access", saved["access_token"])
        self.assertEqual("old-refresh", saved["refresh_token"])
        self.assertEqual("expiring", result["oauth_status"])
        mark.assert_called_once_with("codex-a@example.com-free.json", error=None)


    def test_refresh_grant_posts_only_refresh_fields(self):
        response = Mock(status_code=200)
        response.json.return_value = {"access_token": "new-access", "refresh_token": "new-refresh", "expires_in": 3600}
        with patch.object(service.requests, "post", return_value=response) as post:
            payload = service._request_refresh("old-refresh")

        self.assertEqual("new-refresh", payload["refresh_token"])
        sent = post.call_args.kwargs["data"]
        self.assertEqual("refresh_token", sent["grant_type"])
        self.assertEqual("old-refresh", sent["refresh_token"])
        self.assertNotIn("code", sent)


    def test_scheduled_scan_only_queues_due_refreshable_credentials(self):
        rows = [
            {"filename": "codex-due.json", "oauth_status": "expiring", "oauth_refreshable": True},
            {"filename": "codex-later.json", "oauth_status": "valid", "oauth_refreshable": True},
            {"filename": "codex-no-refresh.json", "oauth_status": "expired", "oauth_refreshable": False},
            {"filename": "codex-revoked.json", "oauth_status": "valid", "oauth_refreshable": True, "sub2api_http_status": 401},
        ]
        with (
            patch.object(service._cfg, "CODEX_TOKEN_AUTO_REFRESH_ENABLED", True),
            patch.object(service.db, "list_codex_accounts", return_value=rows),
            patch.object(service, "enqueue_refresh", return_value={"accepted": True}) as enqueue,
        ):
            result = service.enqueue_due_credentials()

        self.assertEqual(1, result["started"])
        enqueue.assert_called_once_with("codex-due.json", trigger="codex_token_refresh_scheduled")


    def test_refresh_rejects_deactivated_account_projection(self):
        row = {
            "filename": "codex-dead.json",
            "email": "dead@example.com",
            "oauth_status": "deactivated",
            "oauth_account_status": "deactivated",
            "oauth_refreshable": True,
        }
        with patch.object(service.db, "get_codex_account", return_value=row):
            result = service.enqueue_refresh("codex-dead.json")

        self.assertFalse(result["accepted"])
        self.assertEqual("account_deactivated", result["error_code"])


    def test_refresh_rejects_linked_deactivated_account_with_stale_oauth_projection(self):
        row = {
            "filename": "codex-stale-dead.json",
            "email": "stale-dead@example.com",
            "oauth_status": "valid",
            "oauth_refreshable": True,
        }
        account = {
            "id": 17,
            "email": "stale-dead@example.com",
            "account_status": "deactivated",
            "account_status_reason": "account_deactivated",
        }
        with (
            patch.object(service.db, "get_codex_account", return_value=row),
            patch.object(service.db, "get_account_by_email", return_value=account),
            patch.object(service.db, "mark_codex_account_deactivated") as mark_deactivated,
            patch.object(service.operation_runtime_store, "list_reconciliation_accounts", return_value=[]),
            patch.object(service.operation_runtime_store, "active_run_for_account", return_value=None),
            patch.object(service, "_register_worker"),
            patch.object(service, "_durable_submit", return_value={"accepted": True}) as submit,
        ):
            result = service.enqueue_refresh("codex-stale-dead.json")

        self.assertFalse(result["accepted"])
        self.assertEqual("account_deactivated", result["error_code"])
        mark_deactivated.assert_called_once_with(
            "stale-dead@example.com",
            "account_deactivated",
        )
        submit.assert_not_called()
