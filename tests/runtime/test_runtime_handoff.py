"""邮箱批次的交接、幂等与执行所有权。"""
from __future__ import annotations
import threading
import unittest
from unittest.mock import Mock, patch
import uuid
from datetime import datetime, timedelta, timezone
from tests.runtime.support_handoff import HandoffFixture


class HandoffTests(HandoffFixture):
    def test_preview_reads_availability_but_never_claims_remote_or_creates_batch(self):
        result = self.manual.preview({"provider": "icloud_hme", "count": 2})
        self.assertEqual([], result["items"])
        self.assertEqual(2, result["selected"])
        self.assertEqual({}, self.records.rows.get(self.records.EMAIL_BUTLER_IMPORT_BATCHES, {}))
        self.api.create_lease.assert_not_called()

    def test_create_commits_dispatch_request_with_original_batch_and_slots_without_thread(self):
        batch, request = self.create_batch()
        row = self.store.batch(batch["batch_id"])
        self.assertIs(row.get("dispatch_requested"), True)
        items = self.store.items(batch["batch_id"])
        self.assertEqual(2, len(items))
        self.assertEqual(items[0]["idempotency_key"], items[0]["external_ref"])
        batch_insert = next(e for e in self.records.events if e[:2] == ("insert", self.records.EMAIL_BUTLER_IMPORT_BATCHES))
        request_write = next(e for e in self.records.events if e[0] == "patch" and e[3].get("dispatch_requested"))
        self.assertIs(batch_insert[2], request_write[2])
        again = self.manual.create(request)
        self.assertEqual(batch["batch_id"], again["batch_id"])
        self.assertEqual(items, self.store.items(batch["batch_id"]))
        self.api.create_lease.assert_not_called()

    def test_handoff_write_failure_rolls_back_batch_and_original_intents(self):
        self.assertTrue(hasattr(self.store, "request_execution"), "durable request seam absent")
        preview = self.manual.preview({"provider": "icloud_hme", "count": 2})
        with patch.object(self.store, "request_execution", side_effect=RuntimeError("write unavailable")):
            with self.assertRaisesRegex(RuntimeError, "write unavailable"):
                self.manual.create({"preview_token": preview["preview_token"], "request_id": str(uuid.uuid4())})
        self.assertEqual({}, self.records.rows.get(self.records.EMAIL_BUTLER_IMPORT_BATCHES, {}))
        self.assertEqual({}, self.records.rows.get(self.records.EMAIL_BUTLER_IMPORT_ITEMS, {}))

    def test_retry_marks_same_batch_and_does_not_replace_remote_identity_or_spawn(self):
        batch, _ = self.create_batch()
        row = self.store.batch(batch["batch_id"])
        self.records.patch_row(self.records.EMAIL_BUTLER_IMPORT_BATCHES, row["id"],
                               {"status": "partial", "dispatch_requested": False})
        before = self.store.items(batch["batch_id"])
        with patch.object(threading, "Thread", side_effect=AssertionError("Web thread")):
            self.manual.retry(batch["batch_id"])
        self.assertTrue(self.store.batch(batch["batch_id"])["dispatch_requested"])
        self.assertEqual(before, self.store.items(batch["batch_id"]))

    def test_cancel_clears_pending_dispatch_without_releasing_remote_lease(self):
        batch, _ = self.create_batch()
        items = self.store.items(batch["batch_id"])
        with patch.object(threading, "Thread", side_effect=AssertionError("Web thread")):
            receipt = self.manual.cancel(batch["batch_id"])
        self.assertEqual("cancelled", receipt["status"])
        self.assertFalse(self.store.batch(batch["batch_id"])["dispatch_requested"])
        self.assertEqual(items, self.store.items(batch["batch_id"]))
        self.api.create_lease.assert_not_called()

    def test_web_and_closed_gate_do_not_scan_or_claim_batches(self):
        self.assertTrue(hasattr(self.manual, "dispatch_pending_once"), "durable dispatcher absent")
        with patch.object(self.store, "pending_batches", side_effect=AssertionError("must not read dispatch queue")):
            self.assertEqual(0, self.manual.dispatch_pending_once())
            self.role = "worker"
            self.assertEqual(0, self.manual.dispatch_pending_once())

    def test_claim_consumes_only_pending_request_and_checks_gate_before_owner(self):
        batch, _ = self.create_batch()
        self.assertIsNone(self.manual._claim_batch_owner(batch["batch_id"]))
        self.assertTrue(self.store.batch(batch["batch_id"])["dispatch_requested"])
        self.role, self.open = "worker", True
        owned = self.manual._claim_batch_owner(batch["batch_id"])
        self.assertIsNotNone(owned)
        self.assertFalse(self.store.batch(batch["batch_id"])["dispatch_requested"])
        self.assertIsNone(self.manual._claim_batch_owner(batch["batch_id"]))

    def test_reconcile_preserves_unclaimed_durable_request_and_never_retries_claimed_unknown(self):
        batch, _ = self.create_batch()
        self.assertEqual(0, self.manual.reconcile_interrupted())
        row = self.store.batch(batch["batch_id"])
        self.records.patch_row(self.records.EMAIL_BUTLER_IMPORT_BATCHES, row["id"],
                               {"dispatch_requested": False, "worker_owner": {"pid": 999}, "worker_execution_id": "dead"})
        self.assertEqual(1, self.manual.reconcile_interrupted())
        current = self.store.batch(batch["batch_id"])
        self.assertEqual("partial", current["status"])
        self.assertFalse(current["dispatch_requested"])
        self.api.create_lease.assert_not_called()

    def test_waiting_for_permit_exits_on_closed_gate_without_claim_or_remote(self):
        batch, _ = self.create_batch()
        self.role = "worker"
        self.assertIsNone(self.manual._wait_import_execution(
            self.store.batch(batch["batch_id"]), "item:1", Mock(side_effect=AssertionError("must not claim"))))
        self.concurrency.try_admit_and_claim.assert_not_called()

    def test_worker_scans_without_wake_event_and_keeps_same_batch_on_dispatch(self):
        self.assertTrue(hasattr(self.manual, "dispatch_pending_once"))
        batch, _ = self.create_batch()
        self.role, self.open = "worker", True
        self.manual._DISPATCH_WAKE.clear()
        observed = []
        class InlineThread:
            def __init__(self, *, target, **kwargs):
                self.target = target
            def start(self):
                self.target()
            def is_alive(self):
                return False
        with patch.object(self.manual, "_run_batch", side_effect=observed.append), patch.object(threading, "Thread", InlineThread):
            self.assertEqual(1, self.manual.dispatch_pending_once())
        self.assertEqual([batch["batch_id"]], observed)
        self.assertEqual(2, len(self.store.items(batch["batch_id"])))

    def test_stop_keeps_running_batch_reference_and_does_not_mark_batch_cancelled(self):
        self.assertTrue(hasattr(self.manual, "stop_dispatcher"))
        batch, _ = self.create_batch()
        thread = Mock()
        thread.is_alive.return_value = True
        self.manual._BATCH_THREADS[batch["batch_id"]] = thread
        self.assertFalse(self.manual.stop_dispatcher(timeout=0))
        self.assertIs(thread, self.manual._BATCH_THREADS[batch["batch_id"]])
        self.assertEqual("running", self.store.batch(batch["batch_id"])["status"])
        thread.is_alive.return_value = False
        self.assertTrue(self.manual.stop_dispatcher(timeout=0))

    def test_owner_release_outage_is_tracked_without_unmanaged_retry_thread(self):
        batch, _ = self.create_batch()
        self.role, self.open = "worker", True
        owned = self.manual._claim_batch_owner(batch["batch_id"])
        with patch.object(self.manual, "_release_batch_owner_record", side_effect=RuntimeError("store down")), \
                patch.object(threading, "Thread", side_effect=AssertionError("no detached release worker")):
            self.manual._release_batch_owner(owned)
        self.assertEqual(1, self.manual.dispatcher_status()["pending_owner_releases"])
        self.assertFalse(self.manual.stop_dispatcher(timeout=0))
        self.manual._flush_owner_releases()
        self.assertEqual(0, self.manual.dispatcher_status()["pending_owner_releases"])
        self.assertIsNone(self.store.batch(batch["batch_id"])["worker_execution_id"])

    def test_dispatcher_drain_retries_pending_owner_release_before_thread_exit(self):
        self.role, self.open = "worker", True
        captured = []
        class CapturedThread:
            def __init__(self, *, target, **kw):
                captured.append(target)
            def start(self):
                pass
            def is_alive(self):
                return True
        with patch.object(threading, "Thread", CapturedThread):
            self.assertTrue(self.manual.start_dispatcher())
        self.manual._DISPATCH_STOP.set()
        self.manual._OWNER_RELEASE_PENDING["old"] = {"worker_execution_id": "old"}
        with patch.object(self.manual, "_flush_owner_releases",
                          side_effect=self.manual._OWNER_RELEASE_PENDING.clear) as flush:
            captured[0]()
        flush.assert_called_once_with()
        self.assertEqual({}, self.manual._OWNER_RELEASE_PENDING)

    def run_original_item(self, *, saved_lease=None, expired=False):
        batch, _ = self.create_batch()
        row = self.store.batch(batch["batch_id"])
        item = self.store.items(batch["batch_id"])[0]
        item["status"] = "unknown"
        if saved_lease is not None:
            item["lease"] = saved_lease
        if expired:
            item["first_submitted_at"] = (datetime.now(timezone.utc) - timedelta(days=8)).isoformat()
        lease = {"id": "original-lease", "email": "fixture@example.invalid", "status": "active", "service": "openai",
                 "client_id": "fixture-client", "provider": "icloud_hme", "expires_at": None,
                 "external_ref": item["external_ref"]}
        self.api.create_lease.side_effect = None
        self.api.create_lease.return_value = lease
        self.api.get_lease.return_value = lease
        self.api.list_leases.return_value = [lease]
        with patch.object(self.manual, "_wait_import_execution", return_value=object()), \
                patch.object(self.v2, "_finish") as finish:
            self.v2._item(row, item, {"credential_ref": "fixture"}, {"api_base": "https://fixed.invalid/v2", "api_key": "fixture"})
        return item, finish

    def test_unknown_slot_reuses_original_idempotency_external_ref_and_acquisition(self):
        item, finish = self.run_original_item()
        sent = self.api.create_lease.call_args.kwargs
        self.assertEqual(item["idempotency_key"], sent["idempotency_key"])
        self.assertEqual(item["external_ref"], sent["external_ref"])
        self.assertEqual(item["acquisition_id"], finish.call_args.args[3]["acquisition_id"])
        self.assertIsNone(sent["ttl_seconds"])

    def test_saved_original_lease_is_read_and_never_reallocated(self):
        item, finish = self.run_original_item(saved_lease={"id": "original-lease"})
        self.api.create_lease.assert_not_called()
        self.api.get_lease.assert_called_once_with("original-lease", api_base="https://fixed.invalid/v2", api_key="fixture")
        self.assertEqual("original-lease", finish.call_args.args[3]["lease_id"])

    def test_expired_unknown_slot_only_queries_original_external_ref_without_post(self):
        item, finish = self.run_original_item(expired=True)
        self.api.create_lease.assert_not_called()
        self.assertEqual(item["external_ref"], self.api.list_leases.call_args.kwargs["external_ref"])
        self.assertEqual(item["acquisition_id"], finish.call_args.args[3]["acquisition_id"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
