"""Sub2API 自动化仅连接已有授权和同步入口。"""
import unittest
from unittest.mock import ANY, Mock, patch

from core.codex import operation_service, sub2api_sync, token_refresh_service
from core.integrations.sub2api import automatic_sync, client, jobs
from core.storage import sub2api as sub2api_store


class Sub2ApiAutomationIntegrationTests(unittest.TestCase):
    def test_oauth_queues_existing_associations_without_email_import(self):
        filename = "codex-sync.json"
        with (
            patch.object(sub2api_sync.codex_store, "read_codex_credential", return_value=(
                '{"email":"sync@example.test","access_token":"synthetic-token"}', filename,
            )),
            patch.object(jobs, "sync_credential_id", return_value=12),
            patch.object(client, "configured_backend_identity", return_value="backend-test"),
            patch.object(sub2api_store, "association_policy", return_value={
                "disconnected": False, "remote_account_ids": [41, 42],
            }),
            patch.object(client, "upload_and_enable_configured_codex_oauth_credential", return_value={
                "uploaded": True, "enabled": True, "sub2api_account_id": 99, "backend_identity": "backend-test",
            }) as upload,
            patch.object(jobs, "record_sync_success", return_value=True),
            patch.object(jobs, "queue_sync", return_value={"accepted": True, "pending": True, "run_id": 8}) as queue,
        ):
            result = sub2api_sync.sync_confirmed_credential(
                {"file_path": filename}, email="sync@example.test", checkpoint=Mock(), assert_lease=Mock(),
            )
        self.assertEqual("pending", result["status"])
        self.assertTrue(result["queued"])
        upload.assert_not_called()
        queue.assert_called_once_with(
            filename, remote_account_ids=[41, 42], trigger="automatic", expected_backend="backend-test", expected_credential_id=12,
        )

    def test_refresh_queues_existing_associations_without_email_import(self):
        filename = "codex-refresh.json"
        with (
            patch.object(token_refresh_service._cfg, "CODEX_TOKEN_AUTO_SYNC_SUB2API", True),
            patch.object(token_refresh_service.db, "get_codex_account", return_value={
                "filename": filename, "email": "refresh@example.test", "sub2_uploaded_count": 4,
            }),
            patch.object(token_refresh_service.db, "get_account_by_email", return_value={}),
            patch.object(token_refresh_service.db, "read_codex_credential", return_value=(
                '{"email":"refresh@example.test","access_token":"synthetic-token"}', filename,
            )),
            patch.object(jobs, "sync_credential_id", return_value=12),
            patch.object(client, "configured_backend_identity", return_value="backend-test"),
            patch.object(sub2api_store, "association_policy", return_value={
                "disconnected": False, "remote_account_ids": [41, 42],
            }),
            patch.object(client, "upload_and_enable_configured_codex_oauth_credential", return_value={
                "uploaded": True, "enabled": True, "sub2api_account_id": 99, "backend_identity": "backend-test",
            }) as upload,
            patch.object(jobs, "record_sync_success", return_value=True),
            patch.object(jobs, "queue_sync", return_value={"accepted": True, "pending": True, "run_id": 8}) as queue,
        ):
            result = token_refresh_service._sync_sub2_if_needed(filename)
        self.assertEqual("pending", result["status"])
        upload.assert_not_called()
        queue.assert_called_once_with(
            filename, remote_account_ids=[41, 42], trigger="automatic", expected_backend="backend-test", expected_credential_id=12,
        )

    def test_refresh_skips_unavailable_targets_and_only_queues_surviving_targets(self):
        filename = "codex-refresh.json"
        row = {"filename": filename, "email": "refresh@example.test", "sub2_uploaded_count": 4}
        for remote_ids, reason in (
            ([], None), ([42, 43], None),
            ([], "sub2api_sync_cancelled"), ([42, 43], "sub2api_sync_cancelled"),
        ):
            policy_data = {"disconnected": True, "remote_account_ids": remote_ids}
            if reason:
                policy_data["reason_code"] = reason
            with (
                self.subTest(remote_ids=remote_ids, reason=reason),
                patch.object(token_refresh_service._cfg, "CODEX_TOKEN_AUTO_SYNC_SUB2API", True),
                patch.object(token_refresh_service.db, "get_codex_account", return_value=row),
                patch.object(token_refresh_service.db, "get_account_by_email", return_value={}),
                patch.object(token_refresh_service.db, "read_codex_credential", return_value=(
                    '{"email":"refresh@example.test","access_token":"synthetic-token"}', filename
                )),
                patch.object(jobs, "sync_credential_id", return_value=12),
                patch.object(sub2api_store, "association_policy", return_value=policy_data) as policy,
                patch.object(client, "configured_backend_identity", return_value="refresh-backend"),
                patch.object(client, "upload_and_enable_configured_codex_oauth_credential") as upload,
                patch.object(jobs, "record_sync_success", return_value=True),
                patch.object(jobs, "queue_sync", return_value={"accepted": True, "pending": True}) as queue,
            ):
                result = token_refresh_service._sync_sub2_if_needed(filename)
                self.assertEqual("pending" if remote_ids else "skipped", result["status"])
                policy.assert_called_once_with(12, "refresh-backend")
                upload.assert_not_called()
                if remote_ids:
                    queue.assert_called_once_with(
                        filename, remote_account_ids=remote_ids,
                        trigger="automatic", expected_backend="refresh-backend", expected_credential_id=12,
                    )
                else:
                    self.assertEqual(reason or "sub2api_remote_deleted", result["reason_code"])
                    queue.assert_not_called()

    def test_fixed_target_reports_cancellation_when_queue_recheck_finds_cancelled_replacement(self):
        with (
            patch.object(sub2api_store, "association_policy", side_effect=[
                {"disconnected": False, "remote_account_ids": [320]},
                {"disconnected": True, "remote_account_ids": [321], "reason_code": "sub2api_sync_cancelled"},
            ]),
            patch.object(jobs, "queue_sync", return_value={"accepted": True, "items": []}),
        ):
            result = automatic_sync.queue_associated_targets(
                "codex-sync.json", 12, "backend-test", remote_account_ids=[320], trigger="sub2api_monitor",
            )
        self.assertEqual({
            "status": "skipped",
            "reason_code": "sub2api_sync_cancelled",
            "message": "已按用户请求停止 Sub2API 自动同步",
        }, result)

    def test_oauth_skips_cancelled_replacement_before_contacting_sub2api(self):
        filename = "codex-sync.json"
        with (
            patch.object(sub2api_sync.codex_store, "read_codex_credential", return_value=(
                '{"email":"sync@example.test","access_token":"synthetic-token"}', filename,
            )),
            patch.object(jobs, "sync_credential_id", return_value=12),
            patch.object(client, "configured_backend_identity", return_value="backend-test"),
            patch.object(sub2api_store, "association_policy", return_value={
                "disconnected": True, "remote_account_ids": [], "reason_code": "sub2api_sync_cancelled",
            }),
            patch.object(client, "upload_and_enable_configured_codex_oauth_credential") as upload,
            patch.object(jobs, "queue_sync") as queue,
        ):
            result = sub2api_sync.sync_confirmed_credential(
                {"file_path": filename}, email="sync@example.test", checkpoint=Mock(), assert_lease=Mock(),
            )
        self.assertEqual("skipped", result["status"])
        self.assertEqual("sub2api_sync_cancelled", result["reason_code"])
        queue.assert_not_called()
        upload.assert_not_called()

    def test_monitor_refresh_defers_sync_to_original_remote_targets(self):
        original = {"email": "refresh@example.test", "access_token": "old", "refresh_token": "refresh"}
        updated = {**original, "access_token": "new"}
        with patch.object(token_refresh_service, "_load_credential", return_value=(original, "test.json", "refresh")), patch.object(
            token_refresh_service, "_request_refresh", return_value={"access_token": "new", "expires_in": 3600}
        ), patch.object(token_refresh_service, "_persist_refreshed_credential"), patch.object(
            token_refresh_service, "_build_updated_credential", return_value=(updated, False)
        ), patch.object(token_refresh_service, "_sync_sub2_if_needed") as generic_sync:
            result = token_refresh_service._perform_refresh("test.json", persist_pending=False, sync_sub2api=False)
        self.assertTrue(result["credential_persisted"])
        generic_sync.assert_not_called()
        self.assertEqual("deferred_to_original_targets", result["sub2_sync"])

    def test_monitor_refresh_submission_persists_deferred_sync(self):
        filename = "codex-refresh.json"
        row = {"filename": filename, "email": "refresh@example.test", "oauth_refreshable": True}
        with patch.object(token_refresh_service.db, "get_codex_account", return_value=row) as get_credential, patch.object(
            token_refresh_service.db, "get_account_by_email", return_value={"id": 12}
        ), patch.object(token_refresh_service, "decorate_row", return_value=row), patch.object(
            token_refresh_service.operation_runtime_store, "active_run_for_account", return_value=None
        ), patch.object(token_refresh_service.operation_runtime_store, "list_reconciliation_accounts", return_value=[]), patch.object(
            token_refresh_service, "_register_worker"
        ), patch.object(token_refresh_service, "_update_account_state"), patch.object(
            token_refresh_service, "_durable_submit", return_value={"accepted": True, "run_id": 8}
        ) as submit:
            result = token_refresh_service.enqueue_refresh(filename, trigger="sub2api_monitor")
        get_credential.assert_called_once_with(filename)
        self.assertTrue(result["accepted"])
        self.assertTrue(submit.call_args.kwargs["data"]["sub2api_sync_deferred"])
        self.assertEqual(filename, submit.call_args.kwargs["data"]["credential_filename"])

    def test_monitor_oauth_records_fixed_targets_without_account_completion(self):
        account = {"id": 12, "email": "monitor@example.test"}
        with patch.object(operation_service.db, "get_account", return_value=account), patch.object(
            operation_service, "submit", return_value={"accepted": True, "run_id": 8}
        ) as submit, patch.object(client, "configured_backend_identity", return_value="backend-test", create=True):
            result = operation_service.enqueue_oauth(account_id=12, remote_account_ids=[41, 42])
        self.assertTrue(result["accepted"])
        self.assertFalse(submit.call_args.kwargs.get("completion_auth", False))
        self.assertEqual({"backend_identity": "backend-test", "remote_account_ids": [41, 42]},
                         submit.call_args.kwargs["sub2api_targets"])

    def test_refresh_sync_uses_upload_reset_and_enable(self):
        filename = "codex-refresh.json"
        row = {"filename": filename, "email": "refresh@example.test", "sub2_uploaded_count": 1}
        with patch.object(token_refresh_service.db, "get_codex_account", return_value=row) as get_credential, patch.object(
            token_refresh_service.db, "get_account_by_email", return_value={}
        ), patch.object(token_refresh_service.db, "read_codex_credential", return_value=(
            '{"email":"refresh@example.test","access_token":"synthetic-token"}', filename
        )), patch.object(jobs, "sync_credential_id", return_value=12), patch.object(
            client, "configured_backend_identity", return_value="backend-test"
        ), patch.object(sub2api_store, "association_policy", return_value={
            "disconnected": False, "remote_account_ids": [],
        }), patch.object(
            jobs, "record_sync_success", return_value=True,
        ) as confirm, patch.object(
            client, "upload_and_enable_configured_codex_oauth_credential",
            return_value={"uploaded": True, "enabled": True, "sub2api_account_id": 41,
                          "backend_identity": "backend-test"},
        ) as sync:
            result = token_refresh_service._sync_sub2_if_needed(filename)
        get_credential.assert_called_once_with(filename)
        sync.assert_called_once_with(
            {"email": "refresh@example.test", "access_token": "synthetic-token"},
            checkpoint=ANY, expected_backend="backend-test",
        )
        self.assertEqual("success", result["status"])
        self.assertTrue(result["enabled"])
        self.assertEqual(12, confirm.call_args.args[0])

    def test_failed_oauth_sync_saves_retry_without_repeating_authorization(self):
        failure = client.Sub2ApiSyncError("enable_scheduling", "sub2api_timeout", "模拟超时",
                                         uploaded=True, sub2api_account_id=41)
        with patch.object(sub2api_sync.codex_store, "read_codex_credential", return_value=(
            '{"email":"sync@example.test","access_token":"synthetic-token"}', "test.json"
        )), patch.object(jobs, "sync_credential_id", return_value=12), patch.object(
            client, "configured_backend_identity", return_value="backend-test",
        ), patch.object(sub2api_store, "association_policy", return_value={
            "disconnected": False, "remote_account_ids": [],
        }), patch.object(sub2api_sync.codex_store, "mark_codex_sub2_uploaded"), patch.object(
            sub2api_sync.codex_store, "mark_codex_sub2_sync_error"
        ), patch.object(client, "upload_and_enable_configured_codex_oauth_credential", side_effect=failure), patch.object(
            jobs, "record_sync_failure", return_value={"pending": True}
        ) as retry:
            result = sub2api_sync.sync_confirmed_credential(
                {"file_path": "/logical/test.json"}, email="sync@example.test",
                checkpoint=Mock(), assert_lease=Mock(),
            )
        self.assertEqual("failed", result["status"])
        retry.assert_called_once()
        self.assertEqual(41, retry.call_args.args[1]["sub2api_account_id"])

    def test_oauth_checks_disconnection_again_before_remote_creation(self):
        filename = "codex-sync.json"
        import_sent = Mock()

        def upload(_credential, *, checkpoint, **_kwargs):
            checkpoint()
            import_sent()
            return {"uploaded": True, "enabled": True, "sub2api_account_id": 41, "backend_identity": "backend-test"}

        with (
            patch.object(sub2api_sync.codex_store, "read_codex_credential", return_value=(
                '{"email":"sync@example.test","access_token":"synthetic-token"}', filename,
            )),
            patch.object(jobs, "sync_credential_id", return_value=12),
            patch.object(client, "configured_backend_identity", return_value="backend-test"),
            patch.object(sub2api_store, "association_policy", side_effect=[
                {"disconnected": False, "remote_account_ids": []},
                {"disconnected": True, "remote_account_ids": []},
            ]),
            patch.object(client, "upload_and_enable_configured_codex_oauth_credential", side_effect=upload),
            patch.object(jobs, "record_sync_success", return_value=True),
        ):
            result = sub2api_sync.sync_confirmed_credential(
                {"file_path": filename}, email="sync@example.test",
                checkpoint=Mock(), assert_lease=Mock(),
            )
        self.assertEqual("skipped", result["status"])
        import_sent.assert_not_called()

    def test_oauth_retry_keeps_backend_checked_before_hot_reload(self):
        filename = "codex-sync.json"
        backend_changed = client.Sub2ApiSyncError(
            "configuration", "sub2api_backend_changed", "模拟后端已变化", backend_identity="new-backend",
        )
        with (
            patch.object(sub2api_sync.codex_store, "read_codex_credential", return_value=(
                '{"email":"sync@example.test","access_token":"synthetic-token"}', filename,
            )),
            patch.object(sub2api_sync.codex_store, "mark_codex_sub2_sync_error"),
            patch.object(jobs, "sync_credential_id", return_value=12),
            patch.object(client, "configured_backend_identity", return_value="original-backend"),
            patch.object(sub2api_store, "association_policy", return_value={
                "disconnected": False, "remote_account_ids": [],
            }),
            patch.object(client, "upload_and_enable_configured_codex_oauth_credential", side_effect=backend_changed),
            patch.object(jobs, "record_sync_failure") as retry,
        ):
            result = sub2api_sync.sync_confirmed_credential(
                {"file_path": filename}, email="sync@example.test",
                checkpoint=Mock(), assert_lease=Mock(),
            )
        self.assertEqual("sub2api_backend_changed", result["error_code"])
        self.assertEqual("original-backend", retry.call_args.args[1]["backend_identity"])
