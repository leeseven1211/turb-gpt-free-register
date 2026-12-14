from __future__ import annotations
from unittest.mock import patch
from tests.storage_support import account_statement_capture
from concurrent.futures import ThreadPoolExecutor
from core.accounts import bulk_submission
from core.storage.operations import schema, bulk_submission as shared
from tests.storage_support import account_record_fixtures




class AccountBulkSubmissionTestsCases2:
    def test_sql_count_is_bounded_for_twenty_targets(self):
        for account_id in range(1, 22):
            self.account(account_id)
        schema.init_operation_schema()
        settings = {"live_check_driver": "protocol"}
        original = account_statement_capture.original_execute()
        calls = []
        def count_sql(cursor, query, *args, **kwargs):
            calls.append(str(query))
            return original(cursor, query, *args, **kwargs)
        with patch.object(bulk_submission, "_capture", return_value=(settings, tuple(settings), settings)), \
                patch("core.accounts.liveness.service.deployment_unavailable", return_value=None), \
                patch("core.operations.task_gateway.notify_dispatch"), patch.object(account_statement_capture.cursor_target(), "execute", count_sql):
            one = bulk_submission.submit_accounts([21], operation="live")
            first_count = len(calls)
            calls.clear()
            many = bulk_submission.submit_accounts(list(range(1, 21)), operation="live")
            twenty_count = len(calls)
        self.assertEqual(one["started_count"], 1)
        self.assertEqual(many["started_count"], 20)
        self.assertEqual(first_count, twenty_count)
        self.assertLessEqual(twenty_count, 16)

    def test_concurrent_collection_submissions_classify_active_accounts_and_preserve_unrelated(self):
        for account_id in (7, 8, 9):
            self.account(account_id)
        snapshot = {"live_check_driver": "protocol"}
        with patch.object(bulk_submission, "_capture", return_value=(snapshot, tuple(snapshot), snapshot)), \
                patch("core.accounts.liveness.service.deployment_unavailable", return_value=None), \
                patch("core.operations.task_gateway.notify_dispatch"):
            bulk_submission.submit_accounts([7], operation="live")
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(lambda _: bulk_submission.submit_accounts([7, 8, 9], operation="live"), range(2)))
        self.assertEqual(sum(item["started_count"] for item in results), 2)
        self.assertEqual(len(self.tasks()), 3)
        self.assertTrue(all(any(item["id"] == 7 for item in value["skipped"]) for value in results))

    def test_claims_and_tasks_rollback_together_when_collection_creation_fails(self):
        self.account(7)
        with patch("core.operations.task_gateway.notify_dispatch") as notify, \
                patch.object(shared, "create_specs", side_effect=RuntimeError("collection failure")):
            with self.assertRaisesRegex(RuntimeError, "collection failure"):
                bulk_submission.submit_accounts([7], operation="live")
        notify.assert_not_called()
        self.assertIsNone(account_record_fixtures.snapshot_account(7)["live_check_status"])
        self.assertEqual(self.tasks(), [])

    def test_token_precondition_failures_and_plan_busy_keep_original_collections(self):
        self.account(7, access_token="")
        self.account(8)
        snapshot = {"refresh_driver": "protocol", "refresh_protocol_version": "v1", "auto_refresh_at_enabled": True}
        with patch.object(bulk_submission, "_capture", return_value=(snapshot, tuple(snapshot), snapshot)), \
                patch("core.accounts.liveness.service.deployment_unavailable", return_value=None), \
                patch("core.operations.task_gateway.notify_dispatch"):
            token = bulk_submission.submit_accounts([7], operation="token")
            bulk_submission.submit_accounts([8], operation="plan")
            plan = bulk_submission.submit_accounts([8], operation="plan")
        self.assertEqual(token["failed_count"], 1)
        self.assertEqual(token["skipped_count"], 0)
        self.assertNotIn("not_registered", token["failed"][0])
        self.assertEqual(plan["busy_count"], 1)
        self.assertEqual(plan["skipped_count"], 0)

    def test_manual_import_missing_at_returns_classified_failure_without_registration_retry(self):
        self.account(7, access_token="", email_source="manual_import")
        snapshot = {"refresh_driver": "protocol", "refresh_protocol_version": "v1"}
        with patch.object(bulk_submission, "_capture", return_value=(snapshot, tuple(snapshot), snapshot)), \
                patch("core.accounts.liveness.service.deployment_unavailable", return_value=None), \
                patch("core.operations.task_gateway.notify_dispatch") as notify:
            result = bulk_submission.submit_accounts([7], operation="token")

        self.assertEqual(result["started_count"], 0)
        self.assertEqual(result["failed_count"], 1)
        self.assertEqual(result["skipped_count"], 0)
        failure = result["failed"][0]
        self.assertEqual(failure["error_code"], "imported_account_missing_access_token")
        self.assertEqual(failure["error"], "此账号尚无访问令牌（AT），当前无法在 Turb 刷新。")
        self.assertNotIn("not_registered", failure)
        self.assertEqual(self.tasks(), [])
        notify.assert_not_called()

    def test_execution_routes_submit_whole_selection_once(self):
        from webui.app import create_app
        client = create_app(auth_code="synthetic-auth").test_client()
        headers = {"X-Auth-Code": "synthetic-auth"}
        response = {"accepted": True, "started": [{"id": 7, "task_id": 9007199254740993, "run_id": 9007199254740995}],
                    "batch_id": 9007199254740997, "started_count": 1, "skipped": [], "skipped_count": 0}
        for endpoint, body, operation in (
            ("setup-bulk", {"account_ids": [7, 8]}, "setup"),
            ("action-bulk", {"account_ids": [7, 8], "action": "password"}, "password"),
            ("complete-bulk", {"account_ids": [7, 8]}, "complete"),
            ("check-live-bulk", {"account_ids": [7, 8]}, "live"),
            ("refresh-token-bulk", {"account_ids": [7, 8]}, "token"),
            ("check-plan-bulk", {"account_ids": [7, 8]}, "plan"),
            ("c2a/sync-bulk", {"account_ids": [7, 8]}, "c2a"),
        ):
            with self.subTest(endpoint=endpoint), \
                    patch("webui.routes.account_routes.checks._feature_unavailable", return_value=None), \
                    patch("webui.routes.account_routes.integrations._feature_unavailable", return_value=None), \
                    patch.object(bulk_submission, "submit_accounts", return_value=response) as submit:
                result = client.post("/api/accounts/" + endpoint, json=body, headers=headers)
                self.assertEqual(result.status_code, 202)
                self.assertEqual(submit.call_args.args, ([7, 8],))
                self.assertEqual(submit.call_args.kwargs["operation"], operation)
                submit.assert_called_once()
                self.assertEqual(result.json["started"][0]["id"], "7")
                self.assertEqual(result.json["started"][0]["task_id"], "9007199254740993")
                self.assertEqual(result.json["batch_id"], "9007199254740997")
