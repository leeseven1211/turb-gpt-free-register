"""CodexTokenRefreshSubmissionTests：submission_fences 场景，沿用原测试类收集与夹具。"""
from __future__ import annotations
from types import MappingProxyType
from unittest.mock import patch
import config
from config import schema as config_schema
from core.operations import executor as account_operation_executor
from core.codex import token_refresh_service as service


class CodexTokenRefreshDurableSubmissionFencesCases:
    def test_submission_uses_gateway_contract_and_never_direct_executor(self):
        durable_result = {
            "accepted": True,
            "busy": False,
            "reused": False,
            "task_id": 71,
            "run_id": 72,
            "status": "queued",
        }
        with (
            patch.object(service.db, "get_codex_account", return_value=self._row()),
            patch.object(service.db, "get_account_by_email", return_value={"id": 17}),
            patch.object(service.operation_runtime_store, "active_run_for_account", return_value=None),
            patch.object(service.operation_runtime_store, "list_reconciliation_accounts", return_value=[]),
            patch.object(service, "_register_worker"),
            patch.object(service, "_update_account_state"),
            patch.object(service.task_gateway, "submit_durable_operation", return_value=durable_result) as submit,
            patch.object(account_operation_executor.executor, "submit") as direct_submit,
        ):
            result = service.enqueue_refresh(
                "codex-submit@example.test-free.json",
                trigger="manual_bulk",
                batch_id="legacy-batch-id",
                idempotency_key="submit-request-1",
            )

        self.assertTrue(result["accepted"])
        kwargs = submit.call_args.kwargs
        self.assertEqual(service.TASK_TYPE, kwargs["task_type"])
        self.assertEqual("native_operations", kwargs["source_system"])
        self.assertEqual("submit-request-1", kwargs["idempotency_key"])
        self.assertEqual(service.RESOURCE_FAMILY, kwargs["resource_family"])
        self.assertTrue(kwargs["dispatch"])
        self.assertEqual("codex-submit@example.test-free.json", kwargs["data"]["credential_filename"])
        self.assertEqual("legacy-batch-id", kwargs["data"]["legacy_batch_id"])
        self.assertNotIn("config_snapshot", kwargs["data"])
        self.assertEqual({"request_timeout": "CODEX_REQUEST_TIMEOUT"}, kwargs["config_allowlist"])
        self.assertIsInstance(kwargs["config_snapshot"], config_schema.ConfigSnapshot)
        direct_submit.assert_not_called()


    def test_task_center_can_retry_unknown_refresh_with_fresh_idempotency_key(self):
        durable_result = {
            "accepted": True,
            "busy": False,
            "reused": False,
            "task_id": 81,
            "run_id": 82,
            "status": "queued",
        }
        row = self._row(oauth_refresh_error="request_unknown: needs_reconciliation")
        with (
            patch.object(service.db, "get_codex_account", return_value=row),
            patch.object(service.db, "get_account_by_email", return_value={"id": 17}),
            patch.object(service.operation_runtime_store, "active_run_for_account", return_value=None),
            patch.object(
                service.operation_runtime_store,
                "list_reconciliation_accounts",
                return_value=[{"account_id": 17, "run_status": "attention_required"}],
            ),
            patch.object(service, "_register_worker"),
            patch.object(service, "_update_account_state"),
            patch.object(service.task_gateway, "submit_durable_operation", return_value=durable_result) as submit,
        ):
            result = service.enqueue_refresh(
                row["filename"],
                trigger="manual_task_center_retry",
                allow_unknown_manual_retry=True,
            )

        self.assertTrue(result["accepted"])
        kwargs = submit.call_args.kwargs
        self.assertTrue(kwargs["idempotency_key"].startswith(
            f"{service.TASK_TYPE}:{row['filename']}:task-center-retry:"
        ))
        self.assertTrue(kwargs["data"]["manual_retry_unknown"])


    def test_scheduler_still_blocks_unknown_refresh_without_explicit_retry(self):
        row = self._row(oauth_refresh_error="request_unknown: needs_reconciliation")
        with (
            patch.object(service.db, "get_codex_account", return_value=row),
            patch.object(service.db, "get_account_by_email", return_value={"id": 17}),
            patch.object(service.operation_runtime_store, "active_run_for_account", return_value=None),
            patch.object(service.operation_runtime_store, "list_reconciliation_accounts", return_value=[]),
        ):
            result = service.enqueue_refresh(row["filename"], trigger="codex_token_refresh_scheduled")

        self.assertFalse(result["accepted"])
        self.assertEqual(service.NEEDS_RECONCILIATION, result["error_code"])


    def test_submission_uses_published_canonical_snapshot_and_revision(self):
        candidate = config_schema.ConfigSnapshot(
            MappingProxyType({
                "CODEX_REQUEST_TIMEOUT": 17,
                "CODEX_TOKEN_URL": "https://synthetic.invalid/oauth/token",
                "UNRELATED_GLOBAL_SETTING": "must-not-persist",
            }),
            MappingProxyType({"CODEX_REQUEST_TIMEOUT": "test"}),
            revision=0,
        )
        previous_published = config_schema._PUBLISHED_SNAPSHOT
        try:
            published = config_schema.publish_config_snapshot(candidate)
            durable_result = {
                "accepted": True,
                "busy": False,
                "reused": False,
                "task_id": 171,
                "run_id": 172,
                "status": "queued",
            }
            with (
                patch.object(service.db, "get_codex_account", return_value=self._row()),
                patch.object(service.db, "get_account_by_email", return_value={"id": 17}),
                patch.object(service.operation_runtime_store, "active_run_for_account", return_value=None),
                patch.object(service.operation_runtime_store, "list_reconciliation_accounts", return_value=[]),
                patch.object(service, "_register_worker"),
                patch.object(service, "_update_account_state"),
                patch.object(config, "non_sensitive_snapshot", return_value=published) as canonical,
                patch.object(service.task_gateway, "submit_durable_operation", return_value=durable_result) as submit,
            ):
                result = service.enqueue_refresh(
                    "codex-submit@example.test-free.json",
                    idempotency_key="canonical-snapshot-request",
                )
        finally:
            config_schema._PUBLISHED_SNAPSHOT = previous_published

        self.assertTrue(result["accepted"])
        snapshot = submit.call_args.kwargs["config_snapshot"]
        self.assertIs(snapshot, published)
        self.assertEqual(published.revision, snapshot.revision)
        self.assertEqual(17, snapshot["CODEX_REQUEST_TIMEOUT"])
        self.assertEqual({"request_timeout": "CODEX_REQUEST_TIMEOUT"}, submit.call_args.kwargs["config_allowlist"])
        canonical.assert_called_once_with()


    def test_duplicate_durable_submission_returns_busy_from_database(self):
        with (
            patch.object(service.db, "get_codex_account", return_value=self._row()),
            patch.object(service.db, "get_account_by_email", return_value={"id": 17}),
            patch.object(service.operation_runtime_store, "list_reconciliation_accounts", return_value=[]),
            patch.object(service.operation_runtime_store, "active_run_for_account", return_value={"id": 99, "task_id": 98, "status": "queued"}),
            patch.object(service, "_register_worker"),
        ):
            result = service.enqueue_refresh("codex-submit@example.test-free.json")

        self.assertFalse(result["accepted"])
        self.assertTrue(result["busy"])
        self.assertEqual(99, result["run_id"])


    def test_unknown_marker_blocks_normal_submit(self):
        row = self._row(
            oauth_refresh_error="request_unknown: needs_reconciliation",
        )
        with (
            patch.object(service.db, "get_codex_account", return_value=row),
            patch.object(service.db, "get_account_by_email", return_value={"id": 17}),
            patch.object(service, "_register_worker"),
            patch.object(service, "_durable_submit") as submit,
        ):
            blocked = service.enqueue_refresh("codex-submit@example.test-free.json")

        self.assertFalse(blocked["accepted"])
        self.assertEqual(service.NEEDS_RECONCILIATION, blocked["error_code"])
        self.assertEqual("manual_reconcile", blocked["next_action"])
        submit.assert_not_called()


    def test_reconcile_flag_cannot_bypass_unknown_marker_or_send_http(self):
        row = self._row(
            oauth_refresh_error="request_unknown: needs_reconciliation",
        )
        with (
            patch.object(service.db, "get_codex_account", return_value=row),
            patch.object(service.db, "get_account_by_email", return_value={"id": 17}),
            patch.object(service, "_durable_submit") as submit,
            patch.object(service.requests, "post") as post,
        ):
            blocked = service.enqueue_refresh(
                row["filename"], reconcile=True, idempotency_key="reconcile-attempt",
            )

        self.assertFalse(blocked["accepted"])
        self.assertEqual(service.NEEDS_RECONCILIATION, blocked["error_code"])
        self.assertEqual("manual_reconcile", blocked["next_action"])
        submit.assert_not_called()
        post.assert_not_called()
