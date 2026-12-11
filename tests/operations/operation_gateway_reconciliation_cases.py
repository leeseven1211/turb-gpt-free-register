"""中断恢复、对账查询及原生操作投影用例。"""
from __future__ import annotations

from unittest.mock import patch
from core.operations import operation_run_dispatcher, reconciliation, task_gateway
from core.storage.operations import store as operation


class GatewayReconciliationCases:
    def test_crash_after_http_receipt_never_becomes_retryable(self):
        account_id = self._runtime_account("receipt-crash@example.test")
        task = operation.create_runtime_task(
            task_type="synthetic_remote_crash",
            account_id=account_id,
            email="receipt-crash@example.test",
            source_system="synthetic_service",
            source_id="receipt-crash-1",
        )
        run_id = int(task["run"]["id"])
        execution_id = "crashed-receipt-worker"
        operation.claim_run(run_id, execution_id=execution_id, worker_pid=606)
        lease_token = operation.acquire_account_lease(
            account_id=account_id, run_id=run_id, ttl_seconds=120,
        )
        operation.record_remote_intent(
            run_id,
            execution_id=execution_id,
            lease_token=lease_token,
            action="synthetic_token_refresh",
            request_id="receipt-crash-request",
        )
        operation.record_remote_receipt(
            run_id,
            execution_id=execution_id,
            lease_token=lease_token,
            outcome="response_received",
            action="synthetic_token_refresh",
            detail={"http_status": 200},
        )
        with operation._connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"UPDATE {operation._table('operation_runs')} "
                "SET heartbeat_at=now() - interval '1 hour' WHERE id=%s",
                (run_id,),
            )
            cur.execute(
                f"UPDATE {operation._table('account_operation_leases')} "
                "SET expires_at=now() - interval '1 minute' WHERE run_id=%s",
                (run_id,),
            )
        self.assertEqual(1, operation.recover_interrupted_runtime_runs())
        recovered = operation.get_run(run_id)
        self.assertEqual("attention_required", recovered["status"])
        self.assertEqual("request_unknown", recovered["result_summary"]["outcome"])
        self.assertTrue(recovered["result_summary"]["reconcile_required"])
        self.assertEqual(
            "response_received",
            recovered["result_summary"]["remote_intent_state"],
        )
        self.assertEqual(
            [{"action": "retry", "label": "重新执行"}],
            (operation.get_task(int(task["id"])) or {})["next_actions"],
        )

    def test_reconciliation_account_query_deduplicates_before_limit(self):
        account_ids = [
            self._runtime_account("reconcile-many-a@example.test"),
            self._runtime_account("reconcile-many-b@example.test"),
        ]
        for account_id in account_ids:
            for ordinal in range(3):
                task = operation.create_runtime_task(
                    task_type="codex_token_refresh",
                    account_id=account_id,
                    email=f"reconcile-{account_id}-{ordinal}@example.test",
                    source_system="native_operations",
                    source_id=f"reconcile-many-{account_id}-{ordinal}",
                )
                operation.finish_run(
                    int(task["run"]["id"]),
                    status="attention_required",
                    result_summary={
                        "outcome": "request_unknown",
                        "reconcile_required": True,
                        "ordinal": ordinal,
                    },
                )

        rows = operation.list_reconciliation_accounts(
            task_type="codex_token_refresh", limit=2,
        )
        self.assertEqual(account_ids, [int(row["account_id"]) for row in rows])
        self.assertEqual(
            account_ids,
            [
                int(row["account_id"])
                for row in operation.list_reconciliation_accounts(
                    task_type="codex_token_refresh",
                    account_ids=account_ids,
                    limit=1,
                )
            ],
        )

    def test_reconciliation_account_query_fences_unfinished_native_write(self):
        account_id = self._runtime_account("producer-fence@example.test")
        task = operation.create_runtime_task(
            task_type="codex_token_refresh",
            account_id=account_id,
            email="producer-fence@example.test",
            source_system="native_operations",
            source_id="producer-fence-1",
        )
        run_id = int(task["run"]["id"])
        execution_id = "producer-fence-worker"
        operation.claim_run(run_id, execution_id=execution_id, worker_pid=707)
        lease_token = operation.acquire_account_lease(
            account_id=account_id, run_id=run_id, ttl_seconds=120,
        )
        operation.record_remote_intent(
            run_id,
            execution_id=execution_id,
            lease_token=lease_token,
            action="codex_token_refresh",
            request_id="producer-fence-request",
        )
        operation.record_remote_receipt(
            run_id,
            execution_id=execution_id,
            lease_token=lease_token,
            outcome="response_received",
            action="codex_token_refresh",
        )
        fenced = operation.list_reconciliation_accounts(
            task_type="codex_token_refresh", account_ids=[account_id],
        )
        self.assertEqual([account_id], [row["account_id"] for row in fenced])
        self.assertEqual("response_received", fenced[0]["remote_intent_state"])
        self.assertTrue(fenced[0]["reconcile_required"])

        rejected_account_id = self._runtime_account("producer-rejected@example.test")
        rejected_task = operation.create_runtime_task(
            task_type="codex_token_refresh",
            account_id=rejected_account_id,
            email="producer-rejected@example.test",
            source_system="native_operations",
            source_id="producer-rejected-1",
        )
        rejected_run_id = int(rejected_task["run"]["id"])
        rejected_execution = "producer-rejected-worker"
        operation.claim_run(rejected_run_id, execution_id=rejected_execution, worker_pid=708)
        rejected_lease = operation.acquire_account_lease(
            account_id=rejected_account_id, run_id=rejected_run_id, ttl_seconds=120,
        )
        operation.record_remote_intent(
            rejected_run_id,
            execution_id=rejected_execution,
            lease_token=rejected_lease,
            action="codex_token_refresh",
            request_id="producer-rejected-request",
        )
        operation.record_remote_receipt(
            rejected_run_id,
            execution_id=rejected_execution,
            lease_token=rejected_lease,
            outcome="rejected",
            action="codex_token_refresh",
        )
        self.assertEqual(
            [],
            operation.list_reconciliation_accounts(
                task_type="codex_token_refresh", account_ids=[rejected_account_id],
            ),
        )
        operation.finish_run(
            rejected_run_id,
            status="failed",
            execution_id=rejected_execution,
            lease_token=rejected_lease,
            result_summary={"status": "failed"},
        )

    def test_custom_native_source_is_recovered_without_touching_compatibility_rows(self):
        task = operation.create_runtime_task(
            task_type="synthetic_recovery",
            account_id=None,
            email="recovery@example.test",
            source_system="synthetic_service",
            source_id="recovery-run-1",
        )
        run_id = int(task["run"]["id"])
        operation.claim_run(run_id, execution_id="crashed-worker", worker_pid=404)
        with operation._connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"UPDATE {operation._table('operation_runs')} "
                "SET heartbeat_at=now() - interval '1 hour' WHERE id=%s",
                (run_id,),
            )
        self.assertEqual(1, operation.recover_interrupted_runtime_runs())
        self.assertEqual("interrupted", operation.get_run(run_id)["status"])

    def test_stale_runtime_recovery_tick_is_periodic_and_reconciles_projections(self):
        previous = getattr(operation_run_dispatcher, "_LAST_RUNTIME_RECOVERY_AT", None)
        operation_run_dispatcher._LAST_RUNTIME_RECOVERY_AT = 0.0
        try:
            with (
                patch.object(reconciliation, "operation_task_store") as operation_module,
                patch.object(reconciliation, "reconcile_recovered_projections") as reconcile,
            ):
                operation_module.recover_interrupted_runtime_runs.return_value = 1
                self.assertEqual(1, task_gateway._recover_stale_runtime_runs_if_due(now=60.0))
                self.assertEqual(0, task_gateway._recover_stale_runtime_runs_if_due(now=90.0))
                self.assertEqual(1, task_gateway._recover_stale_runtime_runs_if_due(now=121.0))
                self.assertEqual(2, reconcile.call_count)
                operation_module.recover_interrupted_runtime_runs.return_value = 0
                self.assertEqual(0, task_gateway._recover_stale_runtime_runs_if_due(now=182.0))
                self.assertEqual(0, task_gateway._recover_stale_runtime_runs_if_due(now=200.0))
        finally:
            operation_run_dispatcher._LAST_RUNTIME_RECOVERY_AT = previous
