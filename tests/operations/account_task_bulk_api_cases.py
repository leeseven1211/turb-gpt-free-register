"""账号批量刷新与预检回归。"""
from unittest.mock import patch
from core import operation_task_store
from core.accounts import bulk_submission as account_bulk_submission
from core.accounts.liveness import service as live_check_service
from webui.app import create_app
from tests.storage_support import record_fixtures
from tests.storage_support import operations_account_facts as fixture


class AccountBulkApiCases:
    def test_token_refresh_bulk_accepts_more_than_500_accounts_and_deduplicates_ids(self):
        account_ids = record_fixtures.seed_accounts([
            {"email": f"refresh-{index}@example.test", "access_token": "saved-token"} for index in range(501)
        ])
        app = create_app(auth_code="test-auth")
        client = app.test_client()
        client.environ_base["HTTP_X_AUTH_CODE"] = "test-auth"
        with (
            patch("core.runtime.capabilities.require_feature", return_value=(True, "")),
            patch.object(live_check_service, "deployment_unavailable", return_value=None),
            patch.object(live_check_service, "enqueue_account_live_check", side_effect=AssertionError("single enqueue")),
            patch.object(account_bulk_submission, "submit_accounts", wraps=account_bulk_submission.submit_accounts) as submit,
            patch("core.operations.task_gateway.notify_dispatch") as notify,
        ):
            response = client.post(
                "/api/accounts/refresh-token-bulk",
                json={"account_ids": [*account_ids, account_ids[0], str(account_ids[-1])]},
            )

        self.assertEqual(202, response.status_code)
        payload = response.get_json()
        self.assertTrue(payload["ok"])
        self.assertEqual(501, payload["started_count"])
        self.assertEqual([str(value) for value in account_ids], [item["id"] for item in payload["started"]])
        self.assertEqual([], payload["skipped"])
        self.assertEqual(0, payload["failed_count"])
        submit.assert_called_once_with(
            [*account_ids, account_ids[0], str(account_ids[-1])],
            operation="token", trigger="token_refresh_manual", request_key=None,
        )
        notify.assert_called_once()
        batches, runs = fixture.token_refresh_submission_facts()
        self.assertEqual([{
            "batch_type": "token_refresh", "requested_count": 501, "created_by": "token_refresh_manual",
        }], batches)
        self.assertEqual(account_ids, [row["account_id"] for row in runs])
        self.assertTrue(all(row["task_type"] == "token_refresh" and row["trigger"] == "token_refresh_manual"
                            and row["data"]["force_refresh"] for row in runs))


    def test_token_refresh_bulk_http_exposes_manual_import_missing_at_without_task_or_500(self):
        account_id, = record_fixtures.seed_accounts([{
            "email": "manual-import-http@example.test",
            "access_token": "",
            "email_source": "manual_import",
        }])
        client = create_app(auth_code="test-auth").test_client()
        client.environ_base["HTTP_X_AUTH_CODE"] = "test-auth"
        with (
            patch("core.runtime.capabilities.require_feature", return_value=(True, "")),
            patch.object(live_check_service, "deployment_unavailable", return_value=None),
            patch.object(live_check_service, "_captured_proxy_source", return_value="pool"),
            patch("core.operations.task_gateway.notify_dispatch") as notify,
        ):
            response = client.post(
                "/api/accounts/refresh-token-bulk",
                json={"account_ids": [account_id]},
            )

        self.assertEqual(202, response.status_code)
        payload = response.get_json()
        self.assertTrue(payload["ok"])
        self.assertEqual(0, payload["started_count"])
        self.assertEqual(1, payload["failed_count"])
        self.assertEqual(0, payload["skipped_count"])
        self.assertEqual("imported_account_missing_access_token", payload["failed"][0]["error_code"])
        self.assertEqual("此账号尚无访问令牌（AT），当前无法在 Turb 刷新。", payload["failed"][0]["error"])
        notify.assert_not_called()
        self.assertEqual(0, fixture.account_task_count(account_id))


    def test_bulk_account_preflight_preserves_results_and_uses_one_read(self):
        *active_ids, deactivated_id = record_fixtures.seed_accounts([
            *[{"email": f"ready-{action}@example.test", "access_token": "synthetic-at"}
              for action in ("live", "token", "plan")],
            {"email": "deactivated@example.test", "account_status": "deactivated"},
        ])
        overflow_id = 2**63
        missing_id = 2**63 - 1
        app = create_app(auth_code="test-auth")
        client = app.test_client()
        client.environ_base["HTTP_X_AUTH_CODE"] = "test-auth"
        for action, active_id in zip(("check-live", "refresh-token", "check-plan"), active_ids):
            ids = [missing_id, overflow_id, deactivated_id, "bad-id", active_id, str(active_id)]
            with (
                self.subTest(action=action),
                patch("core.runtime.capabilities.require_feature", return_value=(True, "")),
                patch.object(live_check_service, "deployment_unavailable", return_value=None),
                patch.object(live_check_service, "enqueue_account_live_check", side_effect=AssertionError("single enqueue")),
                patch("core.accounts.plans.service.enqueue_account_plan_check", side_effect=AssertionError("single enqueue")),
                patch.object(account_bulk_submission, "submit_accounts", wraps=account_bulk_submission.submit_accounts) as submit,
                patch("core.operations.task_gateway.notify_dispatch"),
                fixture.measure_account_preflight_reads() as account_reads,
            ):
                response = client.post(f"/api/accounts/{action}-bulk", json={"account_ids": ids})
                self.assertEqual(202, response.status_code)
                payload = response.get_json()
                self.assertEqual([str(active_id)], [item["id"] for item in payload["started"]])
                self.assertEqual([
                    (str(overflow_id), "ID 非法"), ("bad-id", "ID 非法"),
                    (str(missing_id), "账号不存在"), (str(deactivated_id), "账号已废号"),
                ], [(item["id"], item["reason"]) for item in payload["skipped"]])
                self.assertEqual(1, len(account_reads))
                submit.assert_called_once()
                self.assertEqual((ids,), submit.call_args.args)
                run = operation_task_store.get_run(payload["started"][0]["run_id"])
                self.assertEqual(active_id, run["account_id"])


    def test_token_refresh_bulk_still_requires_nonempty_id_array(self):
        app = create_app(auth_code="test-auth")
        client = app.test_client()
        client.environ_base["HTTP_X_AUTH_CODE"] = "test-auth"
        with (
            patch("core.runtime.capabilities.require_feature", return_value=(True, "")),
            patch.object(account_bulk_submission, "submit_accounts") as submit,
        ):
            for invalid_ids in (None, [], "1,2", {"id": 1}, 1):
                with self.subTest(account_ids=invalid_ids):
                    response = client.post(
                        "/api/accounts/refresh-token-bulk", json={"account_ids": invalid_ids},
                    )
                    self.assertEqual(400, response.status_code)
                    self.assertFalse(response.get_json()["ok"])

        submit.assert_not_called()
