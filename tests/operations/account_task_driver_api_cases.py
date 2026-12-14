"""账号 API 驱动覆盖与门禁回归。"""
from unittest.mock import patch
from core import operation_task_store
from core.accounts import bulk_submission as account_bulk_submission
from core.accounts.liveness import service as live_check_service
from core.storage import records as record_store
from webui.app import create_app
from tests.storage_support import record_fixtures


class AccountDriverApiCases:
    def test_live_check_and_token_refresh_are_separate_api_actions(self):
        app = create_app(auth_code="test-auth")
        client = app.test_client()
        client.environ_base["HTTP_X_AUTH_CODE"] = "test-auth"
        record_fixtures.seed_accounts([
            {"id": 7, "email": "live@example.test", "access_token": "saved-token"},
            {"id": 8, "email": "refresh@example.test", "access_token": "saved-token"},
        ])
        with (
            patch("core.runtime.capabilities.require_feature", return_value=(True, "")),
            patch.object(live_check_service, "deployment_unavailable", return_value=None),
            patch.object(live_check_service, "enqueue_account_live_check", side_effect=AssertionError("single enqueue")),
            patch.object(account_bulk_submission, "submit_accounts", wraps=account_bulk_submission.submit_accounts) as submit,
            patch("core.operations.task_gateway.notify_dispatch"),
        ):
            live_response = client.post("/api/accounts/check-live-bulk", json={"account_ids": [7]})
            refresh_response = client.post("/api/accounts/refresh-token-bulk", json={"account_ids": [8]})

        self.assertEqual(202, live_response.status_code)
        self.assertEqual(202, refresh_response.status_code)
        self.assertEqual(2, submit.call_count)
        live_call, refresh_call = submit.call_args_list
        self.assertEqual("live", live_call.kwargs["operation"])
        self.assertEqual("manual_bulk", live_call.kwargs["trigger"])
        self.assertEqual("token", refresh_call.kwargs["operation"])
        self.assertEqual("token_refresh_manual", refresh_call.kwargs["trigger"])
        for response, task_type, force_refresh in (
            (live_response, "live_check", False), (refresh_response, "token_refresh", True),
        ):
            self.assertEqual(1, response.json["started_count"])
            run = operation_task_store.get_run(response.json["started"][0]["run_id"])
            self.assertEqual(task_type, run["task_type"])
            self.assertEqual(force_refresh, run["data"]["force_refresh"])


    def test_live_check_bulk_forwards_explicit_driver_override_only_to_live_tasks(self):
        app = create_app(auth_code="test-auth")
        client = app.test_client()
        client.environ_base["HTTP_X_AUTH_CODE"] = "test-auth"
        record_fixtures.seed_accounts([
            {"id": 7, "email": "a@example.test", "access_token": "saved-token"},
            {"id": 8, "email": "b@example.test", "access_token": "saved-token"},
        ])
        with (
            patch("core.runtime.capabilities.require_feature", return_value=(True, "")),
            patch.object(live_check_service, "deployment_unavailable", return_value=None),
            patch.object(live_check_service, "enqueue_account_live_check", side_effect=AssertionError("single enqueue")),
            patch.object(account_bulk_submission, "submit_accounts", wraps=account_bulk_submission.submit_accounts) as submit,
            patch("core.operations.task_gateway.notify_dispatch"),
            patch("config.account.ACCOUNT_LIVE_CHECK_BROWSER_ENABLED", True),
        ):
            response = client.post(
                "/api/accounts/check-live-bulk",
                json={"account_ids": [7], "driver": "browser_roxy"},
            )
            refresh = client.post(
                "/api/accounts/refresh-token-bulk",
                json={"account_ids": [8], "driver": "browser_roxy"},
            )

        self.assertEqual(202, response.status_code)
        self.assertEqual(202, refresh.status_code)
        self.assertEqual("browser_roxy", submit.call_args_list[0].kwargs["parameters"]["driver"])
        self.assertNotIn("parameters", submit.call_args_list[1].kwargs)
        self.assertEqual(1, response.json["started_count"])
        self.assertEqual(1, refresh.json["started_count"])
        live_run = operation_task_store.get_run(response.json["started"][0]["run_id"])
        refresh_run = operation_task_store.get_run(refresh.json["started"][0]["run_id"])
        self.assertEqual("browser_roxy", live_run["data"]["driver"])
        self.assertIsNone(refresh_run["data"]["driver"])


    def test_live_check_bulk_rejects_invalid_driver_before_loading_accounts(self):
        app = create_app(auth_code="test-auth")
        client = app.test_client()
        client.environ_base["HTTP_X_AUTH_CODE"] = "test-auth"
        with (
            patch("core.runtime.capabilities.require_feature", return_value=(True, "")),
            patch.object(record_store, "list_rows") as load_accounts,
        ):
            response = client.post(
                "/api/accounts/check-live-bulk",
                json={"account_ids": [7], "driver": "protocol_v2"},
            )

        self.assertEqual(400, response.status_code)
        self.assertIn("尚未开放", response.get_json()["error"])
        load_accounts.assert_not_called()


    def test_live_check_bulk_rejects_configured_driver_when_gate_is_closed(self):
        app = create_app(auth_code="test-auth")
        client = app.test_client()
        client.environ_base["HTTP_X_AUTH_CODE"] = "test-auth"
        with (
            patch("core.runtime.capabilities.require_feature", return_value=(True, "")),
            patch.object(record_store, "list_rows") as load_accounts,
            patch("config.account.ACCOUNT_LIVE_CHECK_DRIVER", "browser_roxy"),
            patch("config.account.ACCOUNT_LIVE_CHECK_BROWSER_ENABLED", False),
        ):
            response = client.post(
                "/api/accounts/check-live-bulk",
                json={"account_ids": [7]},
            )

        self.assertEqual(400, response.status_code)
        self.assertIn("ACCOUNT_LIVE_CHECK_BROWSER_ENABLED", response.get_json()["error"])
        load_accounts.assert_not_called()
