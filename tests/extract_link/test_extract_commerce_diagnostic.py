"""提链与独立支付从已有执行边界携带诊断。"""
from contextlib import nullcontext
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from core.extract_link import independent_payment as payment
from core.operations.diagnostics import normalize_diagnostic


class ExtractCommerceDiagnosticTests(TestCase):
    def normalize(self, payload, status):
        return normalize_diagnostic(
            context={"task_type": "extract_link", "task_id": 3, "run_id": 4, "status": status},
            observation=payload.get("diagnostic"), evidence=[], legacy=payload,
        )

    def test_unsupported_material_records_identified_local_rejection_without_submitting(self):
        context = SimpleNamespace(run={"data": {"provider_id": "legacy"}}, finish=Mock())
        service = SimpleNamespace(_update_provider_job=Mock())
        context.run_id = 4
        extraction = {"public_state": {"extraction_state": "succeeded", "payment_links": ["https://example.test/no-material"]}}
        with patch.object(payment, "XXSYUNClient") as client:
            payment._execute_payment(context, service, None, False, extraction)
        client.assert_not_called()
        payload = context.finish.call_args.kwargs
        diagnostic = self.normalize(payload, "partial_success")
        self.assertEqual("partial_success", payload["status"])
        self.assertEqual("MATERIAL_UNSUPPORTED", payload["result_summary"]["failure_code"])
        self.assertEqual("xxsyun_payment_material_unsupported", diagnostic["primary"]["reason_code"])
        self.assertEqual("identified", diagnostic["primary"]["resolution"])
        action = next(item for item in diagnostic["actions"] if item["operation"] == "independent_payment_submit")
        self.assertEqual(("not_submitted", "not_applicable"), (action["submission"], action["response"]))

    def test_saved_payment_and_unconfirmed_plus_are_independent_during_defer(self):
        context = SimpleNamespace(run={"data": {"provider_id": "legacy"}}, run_id=4, account_id=5, email="",
                                  checkpoint=Mock(), report=Mock(), defer=Mock(), record_observation=Mock())
        service = SimpleNamespace(_bool_setting=Mock(return_value=True), _update_provider_job=Mock(),
                                  account_task_store=SimpleNamespace(OperationLeaseLost=RuntimeError))
        order = {"id": 20, "submitted_at": None, "payment_state": "succeeded", "summary": {}}
        state = {"extraction_state": "succeeded", "payment_state": "succeeded"}
        from core.accounts.plans import service as plan_service
        with (
            patch.object(payment.db, "get_account", return_value={}),
            patch.object(payment, "_update", side_effect=lambda _ctx, _order, **changes: {**_order, **changes}),
            patch.object(plan_service, "run_account_plan_check_inline", return_value={"accepted": True, "result": {"ok": False}}) as check,
            patch.object(payment, "XXSYUNClient") as client,
        ):
            payment._verify_plus(context, service, {}, state, order, SimpleNamespace(poll_interval=10))
        check.assert_called_once()
        client.assert_not_called()
        context.defer.assert_called_once()
        self.assertIsNotNone(context.record_observation.call_args)
        payload = {"diagnostic": context.record_observation.call_args.kwargs["diagnostic"]}
        diagnostic = self.normalize(payload, "waiting")
        actions = {row["operation"]: row for row in diagnostic["actions"]}
        self.assertEqual("confirmed_success", actions["independent_payment_order"]["business_result"])
        self.assertEqual("unconfirmed", actions["payment_plus_verify"]["business_result"])

    def test_remote_payment_success_is_preserved_when_order_writeback_raises(self):
        for remote_id in (None, "original-order"):
            with self.subTest(remote_id=remote_id):
                context = SimpleNamespace(run={"data": {}}, checkpoint=Mock(), finish=Mock(), record_observation=Mock())
                service = SimpleNamespace(_update_provider_job=Mock())
                order = {"payment_state": "pending", "api_base": "https://example.test", "remote_order_id": remote_id,
                         "submitted_at": "synthetic-prior", "idempotency_key": "synthetic-idempotency",
                         "private": {"api_key": "synthetic-key", "body": {"items": []}}}
                receipt = {"state": "succeeded", "order_id": "original-order", "summary": {}}
                error = RuntimeError("合成支付结果写入失败")
                with (
                    patch.object(payment, "configuration", return_value=SimpleNamespace(timeout=30, poll_interval=10)),
                    patch.object(payment, "XXSYUNClient") as client,
                    patch.object(payment, "_update", side_effect=error) as update,
                ):
                    client.return_value.submit.return_value = client.return_value.get_order.return_value = receipt
                    with self.assertRaises(RuntimeError) as raised:
                        payment._execute_payment(context, service, order, False, {})
                self.assertIs(error, raised.exception)
                update.assert_called_once()
                context.finish.assert_not_called()
                expected = "independent_payment_query" if remote_id else "independent_payment_submit"
                if remote_id:
                    client.return_value.get_order.assert_called_once_with(remote_id)
                    client.return_value.submit.assert_not_called()
                else:
                    client.return_value.submit.assert_called_once_with(order["private"]["body"], order["idempotency_key"])
                    client.return_value.get_order.assert_not_called()
                diagnostic = self.normalize({"diagnostic": getattr(error, "operation_diagnostic", None)}, "failed")
                self.assertEqual("internal.storage", diagnostic["primary"]["reason_code"])
                self.assertEqual("independent_payment_writeback", diagnostic["primary"]["location"]["operation"])
                fact = next(item for item in diagnostic["actions"] if item["operation"] == expected)
                self.assertEqual(("submitted", "received", "confirmed_success", "save_failed"), tuple(
                    fact[axis] for axis in ("submission", "response", "business_result", "local_result")
                ))
                context.record_observation.assert_called_once()

    def test_paid_order_remains_locally_saved_when_plus_followup_write_fails(self):
        for failed_write in ("order_summary", "provider_state"):
            with self.subTest(failed_write=failed_write):
                context = SimpleNamespace(run={"data": {}}, run_id=4, checkpoint=Mock(), finish=Mock(), record_observation=Mock())
                service = SimpleNamespace(_bool_setting=Mock(return_value=False), _update_provider_job=Mock())
                order = {"id": 20, "payment_state": "pending", "api_base": "https://example.test", "remote_order_id": "original-order",
                         "submitted_at": "synthetic-prior", "idempotency_key": "synthetic-idempotency",
                         "private": {"api_key": "synthetic-key", "body": {"items": []}}}
                receipt = {"state": "succeeded", "order_id": "original-order", "summary": {}}
                error = RuntimeError("合成套餐状态写入失败")
                trace = []

                def update(_context, _order, **changes):
                    trace.append("payment" if "payment_state" in changes else "plus_summary")
                    if "payment_state" not in changes and failed_write == "order_summary":
                        raise error
                    return {**_order, **changes}

                def save(_context, _provider, _job_id, _state, _private):
                    trace.append("provider_state")
                    raise error

                service._update_provider_job.side_effect = save
                with (
                    patch.object(payment, "configuration", return_value=SimpleNamespace(timeout=30, poll_interval=10)),
                    patch.object(payment, "XXSYUNClient") as client,
                    patch.object(payment, "_update", side_effect=update),
                ):
                    client.return_value.get_order.return_value = receipt
                    with self.assertRaises(RuntimeError) as raised:
                        payment._execute_payment(context, service, order, False, {})
                self.assertIs(error, raised.exception)
                client.return_value.get_order.assert_called_once_with("original-order")
                client.return_value.submit.assert_not_called()
                context.finish.assert_not_called()
                self.assertEqual(["payment", "plus_summary"] + (["provider_state"] if failed_write == "provider_state" else []), trace)
                diagnostic = self.normalize({"diagnostic": getattr(error, "operation_diagnostic", None)}, "failed")
                cause = diagnostic["primary"]
                self.assertEqual("internal.storage", cause["reason_code"])
                self.assertEqual("plus", cause["location"]["stage"])
                actions = {item["operation"]: item for item in diagnostic["actions"]}
                self.assertEqual("confirmed_success", actions["independent_payment_query"]["business_result"])
                self.assertEqual("saved", actions["independent_payment_query"]["local_result"])
                self.assertEqual("not_applicable", actions["payment_plus_verify"]["business_result"])
                self.assertEqual("save_failed", actions["independent_payment_writeback"]["local_result"])
                context.record_observation.assert_called_once()

    def test_bulk_cancellation_sends_only_actually_transitioned_runs_to_bounded_writer(self):
        from core.storage.extract_link import bulk_cancel

        cancelled = {"id": 7, "task_id": 8, "source_system": "native_operations", "batch_id": None, "account_id": None}
        cursor = Mock()
        cursor.fetchall.side_effect = [[], [cancelled]]
        connection = SimpleNamespace(cursor=lambda: nullcontext(cursor))
        with (
            patch.object(bulk_cancel.operation, "_connect", return_value=nullcontext(connection)),
            patch("core.storage.operations.diagnostic_bulk.write_terminal_run_diagnostics_cur") as write,
        ):
            self.assertEqual([cancelled], bulk_cancel._cancel_chunk([{"run_id": 7}, {"run_id": 9}]))
        write.assert_called_once()
        self.assertIs(cursor, write.call_args.args[0])
        self.assertEqual(("native_operations",), write.call_args.kwargs["source_systems"])
        observations = write.call_args.kwargs["observations"]
        self.assertEqual({7}, set(observations))
        self.assertEqual("user.interrupted", observations[7]["primary"]["reason_code"])

    def test_direct_payment_reconciliation_seals_first_confirmation_without_replacing_prior_revision(self):
        from core.storage.extract_link import jobs

        for revision in (0, 2):
            with self.subTest(revision=revision):
                started = "2026-10-28T15:00:00Z"
                run = {"id": 7, "task_id": 8, "status": "attention_required", "source_system": "native_operations",
                       "cancel_requested_at": None, "completed_at": started, "diagnostic_revision": revision}
                task = {"id": 8, "last_run_id": 7, "account_id": 9, "status": "attention_required", "batch_id": None,
                        "source_system": "native_operations", "task_type": "extract_link", "created_at": started,
                        "data": {"mode": "auto_payment", "provider_id": "legacy"}}
                job = {"job_id": "recorded-order", "provider_id": "legacy", "payment_state": "succeeded", "updated_at": started,
                       "public_state": {"payment_state": "succeeded", "extraction_state": "succeeded"}, "private_data": {}}
                account = {"plan_check_status": "success", "current_plan_type": "plus", "plan_checked_at": "2026-10-28T16:00:00Z"}
                cursor = Mock()
                cursor.fetchone.side_effect = [run, task, job, None]
                connection = SimpleNamespace(cursor=lambda: nullcontext(cursor))
                with (
                    patch.object(jobs, "_reconcile_connection", return_value=nullcontext(connection)),
                    patch.object(jobs.record_store, "get_row", return_value=account),
                    patch("core.storage.operations.diagnostic_bulk.write_terminal_run_diagnostics_cur") as write,
                ):
                    self.assertTrue(jobs._reconcile_completed_payment(7, expected_job_id="recorded-order"))
                if revision:
                    write.assert_not_called()
                    continue
                write.assert_called_once()
                self.assertIs(cursor, write.call_args.args[0])
                self.assertFalse(write.call_args.kwargs["include_legacy"])
                normalized = self.normalize({"diagnostic": write.call_args.kwargs["observations"][7]}, "success")
                self.assertIsNone(normalized["primary"])
                self.assertEqual({"payment": "confirmed_success", "payment_plus_verify": "confirmed_success"}, {
                    action["operation"]: action["business_result"] for action in normalized["actions"]
                })
