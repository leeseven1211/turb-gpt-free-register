"""CodexTokenRefreshDurablePostgresTests：execution 场景，沿用原测试类收集与夹具。"""
from __future__ import annotations
import json
import threading
from types import MappingProxyType
from unittest.mock import Mock, patch
import config
from config import schema as config_schema
from core.codex import token_refresh_service as service
from core.operations import task_gateway
from core.storage.operations import runtime as operation_runtime_store
from tests.storage_support import integration_record_reads
from tests.storage_support import codex_compatibility
from tests.storage_support import integration_private_facts


class CodexTokenRefreshDurableExecutionCases:
    def test_real_submission_persists_only_allowlisted_timeout_and_revision(self):
        _account_id, _email, filename = self._seed_credential("canonical-persist")
        candidate = config_schema.ConfigSnapshot(
            MappingProxyType({
                "CODEX_REQUEST_TIMEOUT": 19,
                "CODEX_TOKEN_URL": "https://synthetic.invalid/oauth/token",
                "UNRELATED_GLOBAL_SETTING": "must-not-persist",
            }),
            MappingProxyType({"CODEX_REQUEST_TIMEOUT": "test"}),
            revision=0,
        )
        previous_published = config_schema._PUBLISHED_SNAPSHOT
        try:
            published = config_schema.publish_config_snapshot(candidate)
            with patch.object(config, "non_sensitive_snapshot", return_value=published):
                submitted = service.enqueue_refresh(
                    filename,
                    trigger="manual",
                    idempotency_key="canonical-persist-request",
                )
        finally:
            config_schema._PUBLISHED_SNAPSHOT = previous_published

        self.assertTrue(submitted["accepted"])
        run = integration_private_facts.operations_store_get_run(int(submitted["run_id"]))
        self.assertEqual(
            {
                "request_timeout": 19,
                "config_snapshot_revision": published.revision,
            },
            run["data"]["config_snapshot"],
        )
        self.assertNotIn("CODEX_TOKEN_URL", run["data"]["config_snapshot"])
        self.assertNotIn("UNRELATED_GLOBAL_SETTING", run["data"]["config_snapshot"])


    def test_preferred_handler_persists_rotated_credentials_and_receipt_calls(self):
        account_id, email, filename = self._seed_credential("preferred")
        created = self._create_run(account_id, email, filename, "preferred-run")
        service._register_worker()
        response = {"access_token": "new-access", "refresh_token": "new-refresh", "expires_in": 3600}
        order = []
        real_persist = service._persist_refreshed_credential

        def persist(*args, **kwargs):
            order.append("credential_persist")
            return real_persist(*args, **kwargs)

        with (
            patch.object(service, "_request_refresh", return_value=response) as refresh,
            patch.object(service, "_sync_sub2_if_needed", return_value={"status": "disabled"}),
            patch.object(service, "_persist_refreshed_credential", side_effect=persist),
            patch.object(task_gateway.OperationHandlerContext, "remote_request_started", create=True) as started,
            patch.object(task_gateway.OperationHandlerContext, "remote_request_receipt", create=True) as receipt,
        ):
            receipt.side_effect = lambda **kwargs: order.append(kwargs["outcome"])
            returned = task_gateway._execute_operation_handler(
                service.TASK_TYPE,
                int(created["run"]["id"]),
            )
            self.settlement_fixture.wait_for_run_released(int(created["run"]["id"]))

        self.assertEqual("success", returned["status"])
        self.assertEqual("success", integration_private_facts.operations_store_get_run(int(created["run"]["id"]))["status"])
        refresh.assert_called_once_with("old-refresh", config_snapshot={"CODEX_REQUEST_TIMEOUT": 5})
        started.assert_called_once()
        self.assertEqual("remote_write", started.call_args.kwargs["intent_kind"])
        self.assertEqual(2, receipt.call_count)
        self.assertEqual("received", receipt.call_args_list[0].kwargs["outcome"])
        self.assertFalse(receipt.call_args_list[0].kwargs["detail"]["terminal"])
        self.assertEqual("confirmed", receipt.call_args_list[1].kwargs["outcome"])
        self.assertTrue(receipt.call_args_list[1].kwargs["detail"]["readback_confirmed"])
        self.assertTrue(receipt.call_args_list[1].kwargs["detail"]["remote_result_confirmed"])
        self.assertTrue(receipt.call_args_list[1].kwargs["detail"]["local_business_writeback_confirmed"])
        self.assertTrue(receipt.call_args_list[1].kwargs["detail"]["local_readback_confirmed"])
        self.assertEqual(["received", "credential_persist", "confirmed"], order)
        text, _ = codex_compatibility.read_codex_credential(filename)
        stored = json.loads(text)
        self.assertEqual("new-access", stored["access_token"])
        self.assertEqual("new-refresh", stored["refresh_token"])
        row = integration_record_reads.find_codex_credential_by_filename( filename)
        self.assertIsNone(row["oauth_refresh_error"])
        summary = integration_private_facts.operations_store_get_run(int(created["run"]["id"]))["result_summary"]
        self.assertTrue(summary["credential_persisted"])
        self.assertTrue(summary["credential_rotated"], summary)
        self.assertTrue(summary["execution_id"])
        run = integration_private_facts.operations_store_get_run(int(created["run"]["id"]))
        self.assertNotIn("diagnostic", run["result_summary"])
        self.assertIsNone(run["diagnostic"]["primary"])
        actions = {item["operation"]: item for item in run["diagnostic"]["actions"]}
        request_id = started.call_args.kwargs["request_id"]
        self.assertEqual(request_id, actions["codex_token_refresh"]["request_id"])
        self.assertEqual("confirmed_success", actions["codex_credential_save"]["business_result"])
        self.assertEqual("confirmed_success", actions["codex_credential_readback"]["business_result"])


    def test_cancel_during_http_settles_rotated_credential_once(self):
        account_id, email, filename = self._seed_credential("cancel-during-http")
        created = self._create_run(account_id, email, filename, "cancel-during-http-run")
        service._register_worker()
        run_id = int(created["run"]["id"])
        http_entered = threading.Event()
        release_http = threading.Event()
        response = Mock(status_code=200)
        response.json.return_value = {
            "access_token": "settled-access",
            "refresh_token": "settled-refresh",
            "expires_in": 604800,
        }

        def blocking_post(*_args, **_kwargs):
            http_entered.set()
            if not release_http.wait(timeout=5):
                raise RuntimeError("synthetic HTTP gate was not released")
            return response

        returned: dict[str, object] = {}

        def run_handler() -> None:
            try:
                returned["result"] = task_gateway._execute_operation_handler(
                    service.TASK_TYPE, run_id,
                )
            except BaseException as exc:  # surface worker failures in the test thread
                returned["error"] = exc

        worker = threading.Thread(target=run_handler, name="synthetic-token-refresh")
        with (
            patch.object(service.requests, "post", side_effect=blocking_post) as post,
            patch.object(service, "_sync_sub2_if_needed", return_value={"status": "disabled"}),
        ):
            worker.start()
            self.assertTrue(http_entered.wait(timeout=5))
            cancelled = operation_runtime_store.request_run_cancel(
                run_id, reason="synthetic cancel during HTTP response wait",
            )
            self.assertEqual("cancelling", cancelled["status"])
            release_http.set()
            worker.join(timeout=5)

        self.assertFalse(worker.is_alive())
        self.assertNotIn("error", returned, returned.get("error"))
        result = returned["result"]
        self.assertEqual("success", result["status"])
        self.assertEqual(1, post.call_count)
        self.settlement_fixture.wait_for_run_released(run_id)

        run = integration_private_facts.operations_store_get_run(run_id)
        self.assertEqual("success", run["status"])
        self.assertEqual("success", run["result_summary"]["status"])
        self.assertTrue(run["result_summary"]["credential_persisted"])
        self.assertTrue(run["result_summary"]["credential_rotated"])
        self.assertIsNotNone(run["cancel_requested_at"])

        text, _ = codex_compatibility.read_codex_credential(filename)
        stored = json.loads(text)
        self.assertEqual("settled-access", stored["access_token"])
        self.assertEqual("settled-refresh", stored["refresh_token"])
        row = integration_record_reads.find_codex_credential_by_filename( filename)
        self.assertIsNone(row["oauth_refresh_error"])

        # The successful settlement has a long-lived access token, so a
        # subsequent producer scan must not create a second refresh attempt.
        with patch.object(service._cfg, "CODEX_TOKEN_AUTO_REFRESH_ENABLED", True):
            due = service.enqueue_due_credentials()
        self.assertEqual(0, due["started"])
        self.assertEqual(1, post.call_count)


    def test_lease_loss_after_http_response_blocks_local_write(self):
        account_id, email, filename = self._seed_credential("lease-loss-after-http")
        created = self._create_run(account_id, email, filename, "lease-loss-after-http-run")
        service._register_worker()
        response = Mock(status_code=200)
        response.json.return_value = {
            "access_token": "must-not-be-written",
            "refresh_token": "must-not-be-written",
            "expires_in": 604800,
        }
        run_id = int(created["run"]["id"])

        with (
            patch.object(service.requests, "post", return_value=response) as post,
            patch.object(service, "_persist_refreshed_credential") as persist,
            patch.object(
                task_gateway.OperationLease,
                "heartbeat",
                side_effect=[True, True, False],
            ),
        ):
            returned = task_gateway._execute_operation_handler(service.TASK_TYPE, run_id)

        self.assertEqual("failed", returned["status"])
        self.assertTrue(returned["reconcile_required"])
        self.assertEqual(1, post.call_count)
        persist.assert_not_called()
        run = integration_private_facts.operations_store_get_run(run_id)
        self.assertEqual("attention_required", run["status"])
        self.assertEqual(service.REQUEST_UNKNOWN, run["result_summary"]["outcome"])
        self.assertTrue(run["result_summary"]["reconcile_required"])
        text, _ = codex_compatibility.read_codex_credential(filename)
        stored = json.loads(text)
        self.assertEqual("old-access", stored["access_token"])
        self.assertEqual("old-refresh", stored["refresh_token"])
