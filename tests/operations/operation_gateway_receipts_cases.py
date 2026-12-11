"""远端请求回执、提交证明与未确认请求的状态用例。"""
from __future__ import annotations

from core.operations import task_gateway
from core.storage.operations import store as operation


class GatewayRemoteReceiptCases:
    def test_remote_receipt_contract_requires_local_commit_and_readback_proof(self):
        account_id = self._runtime_account("receipt-contract@example.test")
        task = operation.create_runtime_task(
            task_type="synthetic_remote_receipt",
            account_id=account_id,
            email="receipt-contract@example.test",
            source_system="synthetic_service",
            source_id="receipt-contract-1",
        )
        run_id = int(task["run"]["id"])
        execution_id = "receipt-worker"
        operation.claim_run(run_id, execution_id=execution_id, worker_pid=505)
        lease_token = operation.acquire_account_lease(
            account_id=account_id, run_id=run_id, ttl_seconds=120,
        )
        self.assertTrue(lease_token)
        operation.record_remote_intent(
            run_id,
            execution_id=execution_id,
            lease_token=lease_token,
            action="synthetic_password_change",
            request_id="receipt-request-1",
        )
        with self.assertRaises(ValueError):
            operation.record_remote_receipt(
                run_id,
                execution_id=execution_id,
                lease_token=lease_token,
                outcome="confirmed",
                action="synthetic_password_change",
            )
        received = operation.record_remote_receipt(
            run_id,
            execution_id=execution_id,
            lease_token=lease_token,
            outcome="received",
            action="synthetic_password_change",
            detail={"remote_response_received": True},
        )
        self.assertEqual(
            "response_received", received["data"]["remote_intent"]["receipt_state"],
        )
        local_commit = operation.record_remote_receipt(
            run_id,
            execution_id=execution_id,
            lease_token=lease_token,
            receipt_state="local_commit_required",
            action="synthetic_password_change",
            detail={"remote_result_confirmed": True},
        )
        self.assertEqual(
            "local_commit_required",
            local_commit["data"]["remote_intent"]["receipt_state"],
        )
        confirmed = operation.record_remote_receipt(
            run_id,
            execution_id=execution_id,
            lease_token=lease_token,
            outcome="confirmed",
            action="synthetic_password_change",
            detail={
                "remote_result_confirmed": True,
                "local_business_writeback_confirmed": True,
                "local_readback_confirmed": True,
            },
        )
        self.assertEqual(
            "confirmed", confirmed["data"]["remote_intent"]["receipt_state"],
        )
        operation.finish_run(
            run_id,
            status="success",
            execution_id=execution_id,
            lease_token=lease_token,
            result_summary={"confirmed": True},
        )

    def _started_refresh(self, source_id):
        account_id = self._runtime_account(f"{source_id}@example.test")
        task = operation.create_runtime_task(
            task_type="token_refresh", account_id=account_id,
            email=f"{source_id}@example.test", source_system="synthetic_service",
            source_id=source_id,
        )
        run_id = int(task["run"]["id"])
        operation.claim_run(run_id, execution_id=source_id, worker_pid=505)
        lease = operation.acquire_account_lease(account_id=account_id, run_id=run_id)
        fence = {"execution_id": source_id, "lease_token": lease}
        operation.record_remote_intent(run_id, action="token_refresh", **fence)
        return run_id, fence

    def test_unconfirmed_receipt_preserves_specific_failure(self):
        run_id, fence = self._started_refresh("specific-failure")
        operation.append_runtime_event(
            run_id, stage="email_otp", state="failed", message="邮箱验证码未完成",
            detail={"error": "email_otp_failed", "cause_code": "email_otp_failed"},
        )
        finished = operation.finish_run(
            run_id, status="failed", message="邮箱验证码未完成", error="email_otp_failed",
            result_summary={"cause_code": "email_otp_failed"}, **fence,
        )
        self.assertEqual("attention_required", finished["status"])
        self.assertEqual("email_otp_failed", finished["error_code"])
        self.assertEqual("email_otp_failed", finished["error_message"])
        self.assertTrue(finished["result_summary"]["reconcile_required"])
        task = operation.get_task(finished["task_id"])
        self.assertEqual("email_otp_failed", task["events"][-2]["error_code"])
        self.assertEqual("邮箱验证码未完成", task["events"][-1]["message"])

    def test_not_submitted_receipt_requires_explicit_proof(self):
        run_id, fence = self._started_refresh("not-submitted-proof")
        for detail in ({}, {"mutation_submitted": True}, {"mutation_submitted": False, "action_dispatched": True}):
            with self.subTest(detail=detail), self.assertRaisesRegex(ValueError, "未提交"):
                operation.record_remote_receipt(run_id, outcome="not_submitted", detail=detail, **fence)

    def test_not_submitted_cannot_downgrade_current_or_legacy_receipt(self):
        for legacy in (False, True):
            for state in ("unknown", "response_received", "local_commit_required", "confirmed"):
                with self.subTest(legacy=legacy, state=state):
                    run_id, fence = self._started_refresh(f"prior-{legacy}-{state}")
                    intent = dict(operation.get_run(run_id)["data"]["remote_intent"])
                    intent["state"] = state
                    if legacy:
                        intent.pop("receipt_state", None)
                    else:
                        intent["receipt_state"] = state
                    with operation._connect() as conn, conn.cursor() as cur:
                        cur.execute(
                            f"UPDATE {operation._table('operation_runs')} "
                            "SET data=jsonb_set(data, '{remote_intent}', %s::jsonb) WHERE id=%s",
                            (operation._json(intent), run_id),
                        )
                    with self.assertRaises(ValueError):
                        operation.record_remote_receipt(
                            run_id, outcome="not_submitted",
                            detail={"mutation_submitted": False, "action_dispatched": False}, **fence,
                        )
                    self.assertEqual(state, operation.get_run(run_id)["data"]["remote_intent"]["state"])

    def test_not_submitted_receipt_closes_failure_and_allows_new_boundary(self):
        run_id, fence = self._started_refresh("not-submitted-close")
        operation.record_remote_receipt(
            run_id, outcome="not_submitted",
            detail={"mutation_submitted": False, "action_dispatched": False}, **fence,
        )
        finished = operation.finish_run(
            run_id, status="failed", error="password_sentinel_failed",
            result_summary={"cause_code": "password_sentinel_failed"}, **fence,
        )
        self.assertEqual("failed", finished["status"])
        self.assertFalse(finished["result_summary"].get("reconcile_required", False))
        second_id, second_fence = self._started_refresh("not-submitted-next")
        operation.record_remote_receipt(
            second_id, outcome="not_submitted",
            detail={"mutation_submitted": False, "action_dispatched": False}, **second_fence,
        )
        next_run = operation.record_remote_intent(
            second_id, action="browser_refresh", request_id="browser-next", **second_fence,
        )
        self.assertEqual("browser-next", next_run["data"]["remote_intent"]["request_id"])

    def test_not_submitted_receipt_recovery_reports_worker_interruption(self):
        run_id, fence = self._started_refresh("not-submitted-recovery")
        operation.record_remote_receipt(
            run_id, outcome="not_submitted",
            detail={"mutation_submitted": False, "action_dispatched": False}, **fence,
        )
        with operation._connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {operation._table('operation_runs')} SET heartbeat_at=now()-interval '1 hour' WHERE id=%s", (run_id,))
            cur.execute(f"UPDATE {operation._table('account_operation_leases')} SET expires_at=now()-interval '1 minute' WHERE run_id=%s", (run_id,))
        self.assertEqual(1, operation.recover_interrupted_runtime_runs())
        recovered = operation.get_run(run_id)
        self.assertEqual("interrupted", recovered["status"])
        self.assertFalse(recovered["result_summary"].get("reconcile_required", False))
        self.assertNotEqual("request_unknown", recovered["error_code"])

    def test_remote_write_exception_cancel_and_premature_result_preserve_unknown_then_allow_retry(self):
        cases = (
            ("started", "exception"), ("response_received", "exception"),
            ("response_received", "cancel_exception"), ("started", "failed"),
            ("started", "cancelled"), ("started", "success"),
            ("confirmed", "failed"),
        )
        for receipt, ending in cases:
            with self.subTest(receipt=receipt, ending=ending):
                kind = f"synthetic_pending_{receipt}_{ending}"
                account_id = self._runtime_account(f"{kind}@example.test")

                def handler(context, *, _receipt=receipt, _ending=ending):
                    with context.lease():
                        context.remote_request_started("synthetic_remote_write")
                        if _receipt != "started":
                            context.remote_request_receipt(
                                outcome=_receipt,
                                detail={
                                    "remote_result_confirmed": True,
                                    "local_business_writeback_confirmed": True,
                                    "local_readback_confirmed": True,
                                } if _receipt == "confirmed" else {},
                            )
                        if _ending == "exception":
                            raise RuntimeError("synthetic local writeback failure")
                        if _ending == "cancel_exception":
                            raise task_gateway.OperationCancelled("synthetic cancel")
                        return task_gateway.OperationResult(_ending)

                self._register(kind, handler)
                submitted = task_gateway.submit_durable_operation(
                    task_type=kind, account_id=account_id, email=f"{kind}@example.test", dispatch=False,
                )
                result = task_gateway._execute_operation_handler(kind, submitted["run_id"])
                persisted = operation.get_run(submitted["run_id"])
                self.assertEqual("attention_required", persisted["status"])
                self.assertEqual("request_unknown", persisted["result_summary"]["outcome"])
                self.assertEqual("failed", result["status"])
                self.assertTrue(result["reconcile_required"])
                self.assertFalse(result["ok"])
                self.assertEqual("attention_required", result["database_status"])
                task = operation.get_task(submitted["task_id"])
                self.assertEqual("retry", task["next_actions"][0]["action"])
                retry = operation.retry_runtime_task(submitted["task_id"])
                self.assertEqual(2, retry["run_no"])
                self.assertEqual(2, len(operation.get_task(submitted["task_id"])["runs"]))
                self.settlement_fixture.wait_for_run_released(submitted["run_id"])

    def test_pending_checkpoint_cannot_be_overwritten_or_receive_another_request_receipt(self):
        account_id = self._runtime_account("checkpoint-fence@example.test")
        task = operation.create_runtime_task(
            task_type="synthetic_checkpoint", account_id=account_id, email="checkpoint-fence@example.test",
        )
        run_id = task["run"]["id"]
        operation.claim_run(run_id, execution_id="checkpoint-worker", worker_pid=909)
        lease = operation.acquire_account_lease(account_id=account_id, run_id=run_id)
        fence = {"execution_id": "checkpoint-worker", "lease_token": lease}
        operation.record_remote_intent(run_id, **fence, action="write", request_id="first")
        for kind in ("read", "remote_write"):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                operation.record_remote_intent(run_id, **fence, action="next", intent_kind=kind)
        with self.assertRaises(ValueError):
            operation.record_remote_receipt(run_id, **fence, outcome="rejected", request_id="second")
        with self.assertRaises(PermissionError):
            operation.record_remote_receipt(
                run_id, execution_id="checkpoint-worker", outcome="rejected",
            )
        self.assertEqual("started", operation.get_run(run_id)["data"]["remote_intent"]["receipt_state"])
        operation.finish_run(run_id, **fence, status="attention_required")

    def test_read_only_receipt_does_not_require_an_account_lease(self):
        task = operation.create_runtime_task(
            task_type="synthetic_read", account_id=None, email="read@example.test",
        )
        run_id = task["run"]["id"]
        operation.claim_run(run_id, execution_id="read-worker", worker_pid=910)
        operation.record_remote_intent(
            run_id, execution_id="read-worker", action="read", intent_kind="read",
        )
        operation.record_remote_receipt(run_id, execution_id="read-worker", outcome="response_received")
        result = operation.finish_run(run_id, execution_id="read-worker", status="success")
        self.assertEqual("success", result["status"])
