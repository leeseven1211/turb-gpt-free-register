"""CodexTokenRefreshDurablePostgresTests：settlement 场景，沿用原测试类收集与夹具。"""
from __future__ import annotations
import json
from unittest.mock import patch
import requests
from core.codex import token_refresh_service as service
from core.operations import task_gateway
from core.storage.operations import runtime as operation_runtime_store
from tests.storage_support import integration_record_reads
from tests.storage_support import codex_token_refresh_durable_scenario
from tests.storage_support import codex_compatibility
from tests.storage_support import integration_private_facts


class CodexTokenRefreshDurableSettlementCases:
    def test_timeout_is_attention_required_and_scheduler_cannot_resubmit(self):
        account_id, email, filename = self._seed_credential("timeout")
        created = self._create_run(account_id, email, filename, "timeout-run")
        service._register_worker()
        with patch.object(service.requests, "post", side_effect=requests.Timeout("synthetic timeout")) as post:
            returned = task_gateway._execute_operation_handler(
                service.TASK_TYPE,
                int(created["run"]["id"]),
            )

        self.assertEqual("failed", returned["status"])
        self.assertTrue(returned["reconcile_required"])
        self.assertEqual(1, post.call_count)
        run = integration_private_facts.operations_store_get_run(int(created["run"]["id"]))
        self.assertEqual("attention_required", run["status"])
        self.assertEqual("request_unknown", run["result_summary"]["outcome"])
        self.assertTrue(run["result_summary"]["reconcile_required"])
        row = integration_record_reads.find_codex_credential_by_filename( filename)
        self.assertIn("request_unknown", row["oauth_refresh_error"])
        blocked = service.enqueue_refresh(filename)
        self.assertFalse(blocked["accepted"])
        self.assertEqual(service.NEEDS_RECONCILIATION, blocked["error_code"])


    def test_manual_submit_is_blocked_by_durable_unknown_without_marker(self):
        account_id, email, filename = self._seed_credential("manual-fence")
        created = self._create_run(account_id, email, filename, "manual-fence-run")
        service._register_worker()
        with patch.object(service.requests, "post", side_effect=requests.Timeout("synthetic timeout")):
            returned = task_gateway._execute_operation_handler(
                service.TASK_TYPE,
                int(created["run"]["id"]),
            )

        self.assertEqual("failed", returned["status"])
        self.assertTrue(returned["reconcile_required"])
        codex_compatibility.mark_codex_oauth_refresh(filename, error=None)
        row = integration_record_reads.find_codex_credential_by_filename( filename)
        self.assertIsNone(row["oauth_refresh_error"])
        with (
            patch.object(service, "_durable_submit") as submit,
            patch.object(service.requests, "post") as post,
        ):
            blocked = service.enqueue_refresh(filename)

        self.assertFalse(blocked["accepted"])
        self.assertEqual(service.NEEDS_RECONCILIATION, blocked["error_code"])
        self.assertTrue(blocked["reconcile_required"])
        submit.assert_not_called()
        post.assert_not_called()


    def test_readback_mismatch_keeps_receipt_unknown(self):
        account_id, email, filename = self._seed_credential("readback-mismatch")
        created = self._create_run(account_id, email, filename, "readback-mismatch-run")
        service._register_worker()
        original_read = service.db.read_codex_credential
        reads = 0

        def read_with_stale_value(name):
            nonlocal reads
            reads += 1
            value = original_read(name)
            if reads == 2:
                stale = json.loads(value[0])
                stale["access_token"] = "old-access"
                return json.dumps(stale), value[1]
            return value

        with (
            patch.object(
                service,
                "_request_refresh",
                return_value={"access_token": "new-access", "refresh_token": "new-refresh", "expires_in": 3600},
            ),
            patch.object(service.db, "read_codex_credential", side_effect=read_with_stale_value),
        ):
            returned = task_gateway._execute_operation_handler(
                service.TASK_TYPE,
                int(created["run"]["id"]),
            )

        self.assertEqual("failed", returned["status"])
        self.assertTrue(returned["reconcile_required"])
        self.assertGreaterEqual(reads, 2)
        run = integration_private_facts.operations_store_get_run(int(created["run"]["id"]))
        intent = (run.get("data") or {}).get("remote_intent")
        self.assertEqual("unknown", intent["receipt_state"])
        receipt = (run.get("data") or {}).get("remote_receipt")
        self.assertEqual("unknown", receipt["outcome"])
        self.assertFalse(receipt["detail"].get("readback_confirmed", False))


    def test_legacy_adapter_keeps_fence_and_marks_unknown_on_writeback_failure(self):
        account_id, email, filename = self._seed_credential("writeback")
        created = self._create_run(account_id, email, filename, "writeback-run")
        with (
            patch.object(service, "_request_refresh", return_value={"access_token": "new-access", "expires_in": 3600}) as refresh,
            patch.object(service.db, "write_codex_credential", side_effect=RuntimeError("synthetic write failure")),
        ):
            result = service._execute_legacy_run(int(created["run"]["id"]))

        self.assertEqual(service.REQUEST_UNKNOWN, result["status"])
        self.assertEqual(1, refresh.call_count)
        run = integration_private_facts.operations_store_get_run(int(created["run"]["id"]))
        self.assertEqual("attention_required", run["status"])
        self.assertTrue(run["result_summary"]["needs_reconciliation"])
        self.assertEqual("codex_refresh_credential_write_failed", run["diagnostic"]["primary"]["reason_code"])
        row = integration_record_reads.find_codex_credential_by_filename( filename)
        self.assertIn(service.REQUEST_UNKNOWN, row["oauth_refresh_error"])
        self.assertFalse(service.enqueue_refresh(filename)["accepted"])


    def test_global_recovery_promotes_pending_marker_before_producer_scan(self):
        account_id, email, filename = self._seed_credential("crash")
        created = self._create_run(account_id, email, filename, "crash-run")
        run_id = int(created["run"]["id"])
        self.assertIsNotNone(integration_private_facts.operations_store_claim_run(run_id, execution_id="crashed-worker", worker_pid=404))
        codex_compatibility.mark_codex_oauth_refresh(filename, error=service.REQUEST_PENDING)
        codex_token_refresh_durable_scenario.global_recovery_promotes_pending_marker_before_producer_scan_database_6(run_id)

        self.assertEqual(1, operation_runtime_store.recover_interrupted_runtime_runs())
        self.assertEqual("interrupted", integration_private_facts.operations_store_get_run(run_id)["status"])
        with patch.object(service, "enqueue_refresh") as enqueue:
            result = service.enqueue_due_credentials()

        self.assertEqual(0, result["started"])
        self.assertEqual(1, result["reconciled"])
        enqueue.assert_not_called()
        row = integration_record_reads.find_codex_credential_by_filename( filename)
        self.assertIn(service.REQUEST_UNKNOWN, row["oauth_refresh_error"])


    def test_success_without_rotated_refresh_token_retains_old_value(self):
        account_id, email, filename = self._seed_credential("retained")
        created = self._create_run(account_id, email, filename, "retained-run")
        with patch.object(service, "_request_refresh", return_value={"access_token": "new-access", "expires_in": 3600}):
            result = service._execute_legacy_run(int(created["run"]["id"]))

        self.assertEqual("success", result["status"])
        text, _ = codex_compatibility.read_codex_credential(filename)
        self.assertEqual("old-refresh", json.loads(text)["refresh_token"])
        self.assertFalse(result["credential_rotated"])
