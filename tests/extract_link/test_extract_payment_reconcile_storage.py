"""独立套餐查询后的本地支付事实补齐，不触发提链或再次支付。"""
from __future__ import annotations

import json
import os
import uuid
from contextlib import contextmanager
from threading import Event, Thread
from unittest.mock import patch

from core import account_task_store
from core.storage import postgres, records as record_store
from core.storage.extract_link import batches as extract_link_batches, jobs as extract_link_jobs
from core.storage.operations import store as operation
from core.storage.operations import projection as operation_projection
from core.operations.progress import build_progress_snapshot
from tests.support_pg import PostgresTestCase


class ExtractPaymentReconcileStorageTests(PostgresTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._previous_operation_schema = os.environ.get("OPERATION_TASK_DB_SCHEMA")
        os.environ["OPERATION_TASK_DB_SCHEMA"] = cls.schema
        cls._schema_patch = patch.object(account_task_store, "_SCHEMA", cls.schema)
        cls._ready_patch = patch.object(account_task_store, "_READY_KEY", "")
        cls._schema_patch.start()
        cls._ready_patch.start()
        operation.reset_ready()

    @classmethod
    def tearDownClass(cls):
        try:
            operation.reset_ready()
            if cls._previous_operation_schema is None:
                os.environ.pop("OPERATION_TASK_DB_SCHEMA", None)
            else:
                os.environ["OPERATION_TASK_DB_SCHEMA"] = cls._previous_operation_schema
        finally:
            cls._ready_patch.stop()
            cls._schema_patch.stop()
            super().tearDownClass()

    def setUp(self):
        operation.init()

    def account(self, **changes):
        return self.seed(record_store.ACCOUNTS, [{
            "email": f"payment-reconcile-{uuid.uuid4().hex}@example.test", "plan_check_status": "success",
            "current_plan_type": "plus", "plan_checked_at": "2026-10-28T16:01:00Z",
            **changes,
        }])[0]

    def completed_state(self):
        return {
            "extraction_state": "succeeded", "payment_state": "unknown", "plus_status": "failed",
            "links": ["https://example.test/checkout"],
            "payment_artifact": {"payment_status": "completed", "platform_plus_status": "inferred",
                "payment_page_url": "https://example.test/checkout", "qr_data": "fixture-qr"},
            "summary": {
                "remote_status": "DONE", "automatic_payment_terminal": True, "remote_polling": False,
                "automatic_payment_status": "COMPLETED", "platform_plus_status": "inferred",
                "entitlement_active": True, "entitlement_inferred": True, "payment_check_status": "completed",
                "automatic_payment_requires_reconcile": True, "local_plan_check_pending": False,
            },
        }

    def task(self, account_id, *, status="attention_required", provider="huanguang", mode="auto_payment", state=None,
             run_data=None, cancelled=False):
        batch = operation.create_runtime_batch(batch_type="extract_link", requested_count=1,
            title="支付事实补齐", data={"workbench_batch": True, "submission_complete": True})
        task = operation.create_runtime_task(task_type="extract_link", account_id=account_id,
            email="payment-reconcile@example.test", batch_id=batch["id"],
            data={"provider_id": provider, "mode": mode, **(run_data or {})})
        state = self.completed_state() if state is None else state
        extract_link_jobs.save_provider_job(task["run"]["id"], provider, "fixture-original-job", state,
            {"job_secret": "fixture-private", "active_job_id": "fixture-original-job"})
        summary = {"payment_status": "unknown", "plus_status": "failed", "outcome": "request_unknown",
            "reconcile_required": True, "failure_stage": "plan_check", "remote_job_id": "fixture-original-job"}
        with operation._connect() as conn, conn.cursor() as cur:
            cur.execute(f"""UPDATE {operation._table('operation_tasks')}
                SET status=%s, created_at='2026-10-28T15:00:00Z', completed_at='2026-10-28T16:00:01Z',
                    error_category='authentication', error_code='token_invalid', error_message='旧套餐核验失败',
                    next_actions='[{{"action":"retry"}}]'::jsonb WHERE id=%s""", (status, task["id"]))
            cur.execute(f"""UPDATE {operation._table('operation_runs')}
                SET status=%s, created_at='2026-10-28T15:00:00Z', completed_at='2026-10-28T16:00:01Z',
                    duration_ms=12000, error_category='authentication', error_code='token_invalid',
                    error_message='旧套餐核验失败', result_summary=%s::jsonb,
                    cancel_requested_at=CASE WHEN %s THEN now() ELSE NULL END WHERE id=%s""",
                (status, json.dumps(summary), cancelled, task["run"]["id"]))
            cur.execute(f"UPDATE {operation._table('extract_link_provider_jobs')} SET updated_at='2026-10-28T16:00:00Z' WHERE run_id=%s",
                (task["run"]["id"],))
        return task

    def failed_stage_events(self, task):
        with operation._connect() as conn, conn.cursor() as cur:
            for stage, state in (("plan_check", "failed"), ("payment", "pending"), ("plus", "failed")):
                event_id = uuid.uuid4().hex
                cur.execute(f"""INSERT INTO {operation._table('operation_events')}
                    (event_uuid,task_id,run_id,source_system,source_id,level,stage,event_type,message,detail,created_at)
                    VALUES (%s,%s,%s,'native_operations',%s,'ERROR',%s,%s,'旧套餐核验失败',%s::jsonb,'2026-10-28T16:00:01Z')""",
                    (event_id, task["id"], task["run"]["id"], event_id, stage, f"stage.{state}", json.dumps({"step_state": state})))

    def test_completed_scan_and_later_plus_atomically_complete_job_run_task_and_batch(self):
        task = self.task(self.account())
        self.failed_stage_events(task)
        before_job = extract_link_jobs.get_provider_job_private(task["run"]["id"])
        before_run = operation.get_run(task["run"]["id"])
        result = extract_link_jobs.reconcile_completed_payments()
        self.assertEqual({"confirmed": 1, "skipped": 0, "failed": 0}, result)
        job = extract_link_jobs.get_provider_job_private(task["run"]["id"])
        run = operation.get_run(task["run"]["id"])
        current = operation.get_task(task["id"], include_events=True)
        self.assertEqual("succeeded", job["payment_state"])
        self.assertEqual("succeeded", job["public_state"]["payment_state"])
        self.assertEqual("confirmed", job["public_state"]["plus_status"])
        self.assertEqual(before_job["public_state"]["payment_artifact"], job["public_state"]["payment_artifact"])
        self.assertEqual(before_job["private_data"], job["private_data"])
        self.assertEqual("local_plan_check", job["public_state"]["summary"]["payment_confirmation_source"])
        self.assertFalse(job["public_state"]["summary"]["automatic_payment_requires_reconcile"])
        self.assertEqual(100, job["public_state"]["summary"]["percent"])
        self.assertIn("确认 Plus 到账", job["public_state"]["summary"]["current_step"])
        self.assertEqual("success", run["status"])
        self.assertEqual("success", current["status"])
        self.assertEqual("ready", current["diagnostic_state"])
        self.assertEqual(1, run["diagnostic_revision"])
        self.assertIsNone(run["diagnostic"]["primary"])
        self.assertEqual({"payment": "confirmed_success", "payment_plus_verify": "confirmed_success"}, {
            action["operation"]: action["business_result"] for action in run["diagnostic"]["actions"]
        })
        self.assertEqual("completed", current["target_status"])
        self.assertEqual([], current["next_actions"])
        self.assertFalse(current["error_message"])
        self.assertFalse(run["error_message"])
        self.assertEqual(before_run["completed_at"], run["completed_at"])
        self.assertEqual(before_run["duration_ms"], run["duration_ms"])
        self.assertEqual("success", run["result_summary"]["outcome"])
        self.assertFalse(run["result_summary"]["reconcile_required"])
        self.assertNotIn("failure_stage", run["result_summary"])
        self.assertEqual(1, extract_link_batches.batch_task_counts([task["batch_id"]])[task["batch_id"]]["payment_succeeded"])
        events = [event for event in current["events"] if event.get("event_type") == "payment.local_reconciled"]
        self.assertEqual(1, len(events))
        snapshot = build_progress_snapshot(task["id"], run["id"], "extract_link", run, current["events"])
        self.assertIsNone(snapshot["failure"])
        for stage in ("payment", "plus", "plan_check"):
            step = next(step for step in snapshot["main_steps"] if stage in step["raw_stages"])
            self.assertEqual("success", step["state"])
        self.assertEqual({"confirmed": 0, "skipped": 0, "failed": 0}, extract_link_jobs.reconcile_completed_payments())

    def test_local_reconciliation_preserves_previous_diagnostic_revision_for_audit(self):
        from core.storage.operations.diagnostics import write_terminal_diagnostic_cur

        task = self.task(self.account())
        run_id = task["run"]["id"]
        with operation._connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT * FROM {operation._table('operation_runs')} WHERE id=%s FOR UPDATE", (run_id,))
            original = write_terminal_diagnostic_cur(cur, run=cur.fetchone(),
                observation={"primary": {"reason_code": "extract_plus_unconfirmed"}}, legacy={})

        self.assertEqual(1, extract_link_jobs.reconcile_completed_payments(account_id=task["account_id"])["confirmed"])
        run = operation.get_run(run_id)
        self.assertEqual("success", run["status"])
        self.assertEqual(original["diagnostic_revision"], run["diagnostic_revision"])
        self.assertEqual(original["diagnostic"], run["diagnostic"])
        current = operation.get_task(task["id"], include_events=False)
        self.assertEqual("stale", current["diagnostic_state"])
        self.assertIsNone(current["diagnostic"])

    def test_missing_or_incomplete_remote_evidence_does_not_infer_payment_from_plus(self):
        cases = [
            ("scan-pending", {"automatic_payment_status": "WAITING_SCAN"}, {}),
            ("polling", {"remote_polling": True}, {}),
            ("remote-running", {"remote_status": "RUNNING"}, {}),
            ("refund", {"automatic_payment_status": "FAILED_REFUNDED"}, {"payment_state": "failed"}),
            ("remote-failure", {"remote_terminal_failure": True}, {}),
            ("chain-error", {"remote_chain_error": "原单后续失败"}, {}),
            ("no-scan-receipt", {}, {"payment_artifact": {}}),
            ("no-extract", {}, {"extraction_state": "failed"}),
        ]
        for name, summary_changes, changes in cases:
            with self.subTest(name=name):
                state = self.completed_state()
                state["summary"].update(summary_changes)
                state.update(changes)
                task = self.task(self.account(), state=state)
                extract_link_jobs.reconcile_completed_payments(account_id=task["account_id"])
                self.assertEqual("attention_required", operation.get_run(task["run"]["id"])["status"])
                self.assertNotEqual("succeeded", extract_link_jobs.get_provider_job_public(task["run"]["id"])["payment_state"])

    def test_plan_check_must_succeed_with_plus_after_remote_result_and_run_finished(self):
        cases = [
            {"plan_check_status": "failed"}, {"current_plan_type": "free"},
            {"plan_checked_at": "2026-10-28T14:59:00Z"},
            {"plan_checked_at": "2026-10-28T15:59:59Z"},
            {"plan_checked_at": "2026-10-28T16:00:01Z"},
            {"plan_checked_at": "bad-time"},
        ]
        for changes in cases:
            with self.subTest(changes=changes):
                task = self.task(self.account(**changes))
                result = extract_link_jobs.reconcile_completed_payments(account_id=task["account_id"])
                self.assertEqual(0, result["confirmed"])
                self.assertEqual("attention_required", operation.get_run(task["run"]["id"])["status"])

    def test_active_cancelled_other_provider_and_extract_only_tasks_are_preserved(self):
        cases = [
            {"status": "running"}, {"status": "queued"}, {"status": "cancelled"},
            {"cancelled": True}, {"provider": "lumen_flow"}, {"mode": "extract_only"},
        ]
        for changes in cases:
            with self.subTest(changes=changes):
                task = self.task(self.account(), **changes)
                before = operation.get_run(task["run"]["id"])
                self.assertEqual(0, extract_link_jobs.reconcile_completed_payments()["confirmed"])
                self.assertEqual(before, operation.get_run(task["run"]["id"]))

    def test_unknown_remote_write_receipt_is_not_bypassed(self):
        task = self.task(self.account(), run_data={"remote_intent": {
            "kind": "remote_write", "action": "extract_link_create", "state": "started",
        }})
        result = extract_link_jobs.reconcile_completed_payments()
        self.assertEqual(0, result["confirmed"])
        self.assertEqual("attention_required", operation.get_run(task["run"]["id"])["status"])

    def test_confirmed_remote_write_receipt_and_private_data_are_preserved(self):
        intent = {"kind": "remote_write", "action": "extract_link_create", "state": "confirmed", "receipt_state": "confirmed"}
        task = self.task(self.account(), run_data={"remote_intent": intent})
        self.assertEqual(1, extract_link_jobs.reconcile_completed_payments()["confirmed"])
        self.assertEqual(intent, operation.get_run(task["run"]["id"])["data"]["remote_intent"])

    def test_account_scope_only_reconciles_selected_account(self):
        first = self.task(self.account())
        second = self.task(self.account())
        self.assertEqual(1, extract_link_jobs.reconcile_completed_payments(account_id=first["account_id"])["confirmed"])
        self.assertEqual("attention_required", operation.get_run(second["run"]["id"])["status"])

    def test_archived_account_can_reconcile_existing_history_without_starting_a_task(self):
        task = self.task(self.account(archived=True))
        self.assertEqual(1, extract_link_jobs.reconcile_completed_payments()["confirmed"])
        self.assertEqual("success", operation.get_run(task["run"]["id"])["status"])

    def test_later_extract_task_on_same_account_protects_old_payment_attribution(self):
        account_id = self.account()
        older = self.task(account_id)
        newer = self.task(account_id, state={"extraction_state": "failed", "payment_state": "not_started"})
        result = extract_link_jobs.reconcile_completed_payments(account_id=account_id)
        self.assertEqual(0, result["confirmed"])
        self.assertEqual("attention_required", operation.get_run(older["run"]["id"])["status"])
        self.assertEqual("attention_required", operation.get_run(newer["run"]["id"])["status"])

    def test_old_run_is_not_reconciled_after_task_has_a_retry(self):
        task = self.task(self.account())
        retried = operation.retry_runtime_task(task["id"])
        self.assertEqual(0, extract_link_jobs.reconcile_completed_payments()["confirmed"])
        self.assertEqual("attention_required", operation.get_run(task["run"]["id"])["status"])
        self.assertEqual("queued", operation.get_run(retried["id"])["status"])

    def test_xxsyun_completed_receipt_uses_same_independent_plus_confirmation(self):
        state = self.completed_state()
        state["summary"].update(automatic_payment_status="XXSYUN_COMPLETED", xxsyun_status="completed")
        state["payment_artifact"]["payment_status"] = "verification_unavailable"
        task = self.task(self.account(), state=state)
        self.assertEqual(1, extract_link_jobs.reconcile_completed_payments()["confirmed"])
        self.assertEqual("succeeded", extract_link_jobs.get_provider_job_public(task["run"]["id"])["payment_state"])

    def test_legacy_confirmed_payment_and_later_plus_complete_the_task(self):
        state = {"extraction_state": "succeeded", "payment_state": "succeeded", "plus_status": "failed"}
        task = self.task(self.account(), provider="legacy", state=state)
        self.assertEqual(1, extract_link_jobs.reconcile_completed_payments()["confirmed"])
        self.assertEqual("success", operation.get_run(task["run"]["id"])["status"])
        self.assertEqual("confirmed", extract_link_jobs.get_provider_job_public(task["run"]["id"])["public_state"]["plus_status"])
        counts = extract_link_batches.batch_task_counts([task["batch_id"]])[task["batch_id"]]
        self.assertEqual(1, counts["payment_succeeded"])
        self.assertEqual(1, counts["plus_confirmed"])
        self.assertEqual(1, extract_link_jobs.list_workbench_page(batch_id=task["batch_id"], status="plus_confirmed")["total"])

    def test_legacy_pending_and_explicit_failure_do_not_confirm_payment_from_plus(self):
        for state in (
            {"extraction_state": "succeeded", "payment_state": "pending"},
            {"extraction_state": "failed", "payment_state": "succeeded", "summary": {"remote_terminal_failure": True}},
            {"extraction_state": "succeeded", "payment_state": "succeeded", "summary": {"automatic_payment_status": "CANCELLED"}},
        ):
            with self.subTest(state=state):
                task = self.task(self.account(), provider="legacy", state=state)
                self.assertEqual(0, extract_link_jobs.reconcile_completed_payments(account_id=task["account_id"])["confirmed"])
                self.assertEqual("attention_required", operation.get_run(task["run"]["id"])["status"])

    def test_new_sync_run_reuses_later_account_check_with_confirmed_original_payment(self):
        state = {"extraction_state": "succeeded", "payment_state": "succeeded", "plus_status": "pending"}
        task = self.task(self.account(), provider="legacy", state=state)
        sync = operation.retry_runtime_task(task["id"], data={"workbench_action": "sync_status", "provider_job_run_id": task["run"]["id"]})
        extract_link_jobs.save_provider_job(sync["id"], "legacy", "fixture-original-job", state, {})
        with operation._connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {operation._table('operation_tasks')} SET status='attention_required' WHERE id=%s", (task["id"],))
            cur.execute(f"UPDATE {operation._table('operation_runs')} SET status='attention_required', completed_at='2026-10-28T16:02:00Z' WHERE id=%s", (sync["id"],))
            cur.execute(f"UPDATE {operation._table('extract_link_provider_jobs')} SET updated_at='2026-10-28T16:02:00Z' WHERE run_id=%s", (sync["id"],))
        self.assertEqual(1, extract_link_jobs.reconcile_completed_payments(account_id=task["account_id"])["confirmed"])
        self.assertEqual("success", operation.get_run(sync["id"])["status"])
        self.assertEqual("attention_required", operation.get_run(task["run"]["id"])["status"])

    def test_finished_manual_paid_order_with_failed_arrival_is_reconciled_once(self):
        state = {"extraction_state": "succeeded", "payment_state": "succeeded", "plus_status": "failed"}
        task = self.task(self.account(), status="success", provider="legacy", mode="manual_payment", state=state)
        self.assertEqual(1, extract_link_jobs.reconcile_completed_payments(account_id=task["account_id"])["confirmed"])
        job = extract_link_jobs.get_provider_job_public(task["run"]["id"])
        self.assertEqual("confirmed", job["public_state"]["plus_status"])
        self.assertEqual(0, extract_link_jobs.reconcile_completed_payments(account_id=task["account_id"])["confirmed"])

    def test_paid_running_extraction_is_completed_with_independent_arrival(self):
        state = {"extraction_state": "running", "payment_state": "succeeded", "plus_status": "pending"}
        task = self.task(self.account(), provider="legacy", state=state)
        self.assertEqual(1, extract_link_jobs.reconcile_completed_payments(account_id=task["account_id"])["confirmed"])
        job = extract_link_jobs.get_provider_job_public(task["run"]["id"])
        self.assertEqual("succeeded", job["extraction_state"])
        self.assertEqual("succeeded", job["public_state"]["extraction_state"])

    def test_worker_exit_after_arrival_writeback_reconciles_without_network_or_new_run(self):
        for status, already_confirmed in (("interrupted", False), ("attention_required", False), ("interrupted", True)):
            with self.subTest(status=status, already_confirmed=already_confirmed):
                summary = ({"payment_confirmation_source": "local_plan_check",
                            "payment_confirmed_plan_checked_at": "2026-10-28T16:01:00Z"}
                           if already_confirmed else {"local_plan_check_pending": True})
                task = self.task(self.account(), status=status, provider="legacy", state={
                    "extraction_state": "succeeded", "payment_state": "succeeded",
                    "plus_status": "confirmed" if already_confirmed else "pending", "summary": summary})
                run_id = task["run"]["id"]
                with operation._connect() as conn, conn.cursor() as cur:
                    cur.execute(f"UPDATE {operation._table('operation_runs')} SET completed_at=now(), "
                                "result_summary=result_summary || %s::jsonb WHERE id=%s",
                                (json.dumps({"cause_code": "worker_interrupted"}), run_id))
                    cur.execute(f"UPDATE {operation._table('extract_link_provider_jobs')} "
                                "SET private_data=private_data || %s::jsonb, "
                                "updated_at=CASE WHEN %s THEN '2026-10-28T16:02:00Z'::timestamptz ELSE updated_at END "
                                "WHERE run_id=%s", (json.dumps({"local_reconcile": {}}), already_confirmed, run_id))
                self.assertEqual(1, extract_link_jobs.reconcile_completed_payments(account_id=task["account_id"])["confirmed"])
                self.assertEqual("success", operation.get_task(task["id"])["status"])
                self.assertEqual("success", operation.get_run(run_id)["status"])
                self.assertEqual(run_id, operation.get_task(task["id"])["last_run_id"])
                self.assertEqual(0, extract_link_jobs.reconcile_completed_payments(account_id=task["account_id"])["confirmed"])

    def test_paid_interrupted_arrival_does_not_revive_paused_batch_or_unmarked_history(self):
        for marked, batch_status in ((True, "paused"), (False, "waiting")):
            with self.subTest(marked=marked, batch_status=batch_status):
                task = self.task(self.account(), status="interrupted", provider="legacy", state={
                    "extraction_state": "succeeded", "payment_state": "succeeded", "plus_status": "pending",
                    "summary": {"local_plan_check_pending": True} if marked else {}})
                with operation._connect() as conn, conn.cursor() as cur:
                    cur.execute(f"UPDATE {operation._table('operation_batches')} SET status=%s WHERE id=%s", (batch_status, task["batch_id"]))
                self.assertEqual(0, extract_link_jobs.reconcile_completed_payments(account_id=task["account_id"])["confirmed"])
                self.assertEqual("interrupted", operation.get_run(task["run"]["id"])["status"])

    def test_saved_original_arrival_survives_newer_extract_task(self):
        task = self.task(self.account(), status="interrupted", provider="legacy", state={
            "extraction_state": "succeeded", "payment_state": "succeeded", "plus_status": "confirmed",
            "summary": {"payment_confirmation_source": "local_plan_check",
                        "payment_confirmed_plan_checked_at": "2026-10-28T16:01:00Z"}})
        run_id = task["run"]["id"]
        with operation._connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {operation._table('extract_link_provider_jobs')} "
                        "SET private_data=private_data || %s::jsonb, updated_at=now() WHERE run_id=%s",
                        (json.dumps({"local_reconcile": {}}), run_id))
        newer = operation.create_runtime_task(task_type="extract_link", account_id=task["account_id"],
            email="newer-extract@example.test", data={"provider_id": "legacy", "mode": "extract_only"})
        self.assertEqual(1, extract_link_jobs.reconcile_completed_payments(account_id=task["account_id"])["confirmed"])
        self.assertEqual("success", operation.get_run(run_id)["status"])
        self.assertEqual("queued", operation.get_task(newer["id"])["status"])

    def test_item_failure_rolls_back_all_changes_and_continues_other_items(self):
        first = self.task(self.account())
        second = self.task(self.account())
        refresh = operation_projection._refresh_batches
        calls = []
        def fail_first(cur, batch_ids):
            calls.append(batch_ids)
            if len(calls) == 1:
                raise RuntimeError("fixture-private-error")
            return refresh(cur, batch_ids)
        with patch.object(operation_projection, "_refresh_batches", side_effect=fail_first):
            result = extract_link_jobs.reconcile_completed_payments()
        self.assertEqual({"confirmed": 1, "skipped": 0, "failed": 1}, result)
        self.assertEqual("attention_required", operation.get_run(first["run"]["id"])["status"])
        self.assertEqual("unknown", extract_link_jobs.get_provider_job_public(first["run"]["id"])["payment_state"])
        self.assertEqual("success", operation.get_run(second["run"]["id"])["status"])

    @contextmanager
    def bounded_wait(self):
        # A regression must fail instead of waiting indefinitely for this test's holder.
        connect = operation._common._connect

        @contextmanager
        def connection():
            with connect() as conn:
                conn.execute("SET LOCAL statement_timeout='900ms'")
                yield conn

        with patch.object(operation._common, "_connect", connection):
            yield

    def test_busy_run_and_task_do_not_block_other_payments(self):
        first = self.task(self.account())
        second = self.task(self.account())
        for table, row_id in (("operation_runs", first["run"]["id"]), ("operation_tasks", first["id"])):
            with self.subTest(table=table), postgres.connect() as holder:
                holder.execute(f"SELECT id FROM {operation._table(table)} WHERE id=%s FOR UPDATE", (row_id,))
                with self.bounded_wait():
                    result = extract_link_jobs.reconcile_completed_payments()
                self.assertEqual(1, result["skipped"])
                self.assertEqual(0, result["failed"])
                self.assertEqual("success", operation.get_run(second["run"]["id"])["status"])
                self.assertEqual("attention_required", operation.get_run(first["run"]["id"])["status"])
                if table == "operation_tasks":
                    # The Run was acquired first and must already have been released.
                    with postgres.connect() as observer:
                        observer.execute(f"SELECT id FROM {operation._table('operation_runs')} WHERE id=%s FOR UPDATE NOWAIT",
                                         (first["run"]["id"],))
        self.assertEqual({"confirmed": 1, "skipped": 0, "failed": 0},
                         extract_link_jobs.reconcile_completed_payments(account_id=first["account_id"]))

    def test_busy_batch_rolls_back_payment_changes_and_retries_once(self):
        task = self.task(self.account())
        run_id = task["run"]["id"]
        with postgres.connect() as holder, holder.cursor() as cur:
            operation_projection._lock_projection_batch(cur, task["batch_id"])
            with self.bounded_wait():
                result = extract_link_jobs.reconcile_completed_payments(account_id=task["account_id"])
            self.assertEqual({"confirmed": 0, "skipped": 1, "failed": 0}, result)
            self.assertEqual("attention_required", operation.get_run(run_id)["status"])
            self.assertEqual("unknown", extract_link_jobs.get_provider_job_public(run_id)["payment_state"])
            events = operation.get_task(task["id"], include_events=True)["events"]
            self.assertFalse(any(event["event_type"] == "payment.local_reconciled" for event in events))
        self.assertEqual(1, extract_link_jobs.reconcile_completed_payments(account_id=task["account_id"])["confirmed"])
        self.assertEqual(0, extract_link_jobs.reconcile_completed_payments(account_id=task["account_id"])["confirmed"])

    def test_global_sweep_advances_past_persistently_unconfirmed_payments_and_wraps(self):
        older = [self.task(self.account(current_plan_type="free")) for _ in range(2)]
        newer = self.task(self.account())
        with patch.object(extract_link_jobs, "_RECONCILE_PAGE_SIZE", 2, create=True):
            self.assertEqual({"confirmed": 0, "skipped": 2, "failed": 0},
                             extract_link_jobs.reconcile_completed_payments())
            self.assertEqual("attention_required", operation.get_run(newer["run"]["id"])["status"])
            self.assertEqual({"confirmed": 1, "skipped": 0, "failed": 0},
                             extract_link_jobs.reconcile_completed_payments())
            self.assertEqual("success", operation.get_run(newer["run"]["id"])["status"])
            record_store.patch_row(record_store.ACCOUNTS, older[0]["account_id"], {"current_plan_type": "plus"})
            self.assertEqual(1, extract_link_jobs.reconcile_completed_payments()["confirmed"])

    def test_account_check_can_revisit_an_item_already_examined_in_global_pass(self):
        first = self.task(self.account(current_plan_type="free"))
        second = self.task(self.account())
        with patch.object(extract_link_jobs, "_RECONCILE_PAGE_SIZE", 1):
            self.assertEqual({"confirmed": 0, "skipped": 1, "failed": 0},
                             extract_link_jobs.reconcile_completed_payments())
            record_store.patch_row(record_store.ACCOUNTS, first["account_id"], {"current_plan_type": "pro"})
            self.assertEqual({"confirmed": 1, "skipped": 0, "failed": 0},
                             extract_link_jobs.reconcile_completed_payments(account_id=first["account_id"]))
            self.assertEqual("attention_required", operation.get_run(second["run"]["id"])["status"])
            self.assertEqual({"confirmed": 1, "skipped": 0, "failed": 0},
                             extract_link_jobs.reconcile_completed_payments())

    def test_global_candidate_discovery_returns_while_table_is_locked_then_retries(self):
        task = self.task(self.account())
        attempted = []
        done = Event()

        def sweep():
            try:
                attempted.append(extract_link_jobs.reconcile_completed_payments())
            finally:
                done.set()

        worker = Thread(target=sweep)
        with patch.object(extract_link_jobs, "_RECONCILE_SWEEP_SECONDS", 0.1):
            try:
                with postgres.connect() as holder:
                    holder.execute(f"LOCK TABLE {operation._table('extract_link_provider_jobs')} IN ACCESS EXCLUSIVE MODE")
                    worker.start()
                    self.assertTrue(done.wait(2), "全局查询等待候选表锁，阻塞了调度线程")
            finally:
                worker.join(3)
        self.assertEqual([{"confirmed": 0, "skipped": 0, "failed": 0}], attempted)
        self.assertEqual("attention_required", operation.get_run(task["run"]["id"])["status"])
        self.assertEqual(1, extract_link_jobs.reconcile_completed_payments()["confirmed"])
