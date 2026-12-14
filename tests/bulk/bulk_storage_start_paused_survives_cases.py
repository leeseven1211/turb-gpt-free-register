"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from core.storage.operations.bulk_selection_freeze import freeze_account_selection
import uuid
from unittest.mock import patch
from core.storage.operations import bulk, bulk_common as common, store
from tests.storage_support import bulk_record_facts
from tests.storage_support import bulk_storage_facts as facts
from tests.storage_support import bulk_storage_work_facts as work_facts
from tests.storage_support import bulk_lifecycle_facts as lifecycle
from tests.storage_support import bulk_native_submitter


class BulkStorageTestsPart1:
    def setUp(self):
        lifecycle.reset_bulk_readiness()
        lifecycle.initialize_bulk_store()
        self.settings = patch(
            "core.bulk_operations.catalog.capture_settings",
            return_value={"config_revision": "test-v1", "effective_settings": {}},
        )
        self.settings.start()
        self.addCleanup(self.settings.stop)

    def accounts(self, count=3):
        return bulk_record_facts.seed_accounts(

            [
                {
                    "email": f"isolated-{uuid.uuid4().hex}-{i}@example.test",
                    "created_at": "2026-10-15T10:00:00",
                    "updated_at": "2026-10-15T10:00:00",
                }
                for i in range(count)
            ],
        )

    def selection(self, ids=None, **kwargs):
        source = {"kind": "ids", "ids": ids} if ids is not None else {"kind": "query", "query": {}}
        source.update(kwargs)
        result = bulk.create_selection(
            request_key=uuid.uuid4().hex,
            source=source,
            operation_key="plan_check",
            parameters={},
            config_revision="test-v1",
        )
        return freeze_account_selection(result["id"])

    def batch(self, count=3):
        selection = self.selection(self.accounts(count))
        return self.consume(selection)

    def consume(self, selection, key=None, **execution):
        return bulk.create_batch(
            request_key=key or uuid.uuid4().hex,
            selection_id=selection["id"],
            selection_revision=1,
            operation_key="plan_check",
            parameters={},
            config_revision="test-v1",
            max_concurrency=16,
            **execution,
        )

    submitter = staticmethod(bulk_native_submitter.submitter)

    def test_start_paused_survives_restart_and_resumes_same_targets(self):
        selection = self.selection(self.accounts(3))
        batch = self.consume(selection, key="create-paused", start_paused=True)
        replay = self.consume(selection, key="create-paused", start_paused=True)
        self.assertEqual(batch["id"], replay["id"])
        self.assertTrue(batch["is_paused"])
        lifecycle.reset_bulk_readiness()
        lifecycle.initialize_bulk_store()
        self.assertTrue(bulk.get_batch(batch["id"])["is_paused"])
        self.assertEqual([], bulk.list_active_batches())
        self.assertEqual(0, bulk.process_batch(batch["id"], self.submitter)["submitted"])
        self.assertEqual(1, bulk.list_batches(control_state="paused")["summary"]["paused_batches"])
        self.assertEqual([], bulk.list_batches(control_state="active")["items"])
        command = bulk.request_control(batch["id"], request_key="resume-created", action="resume", expected_control_revision=1)
        self.assertEqual("completed", command["state"])
        self.assertEqual(3, bulk.process_batch(batch["id"], self.submitter)["submitted"])
        self.assertEqual(0, bulk.process_batch(batch["id"], self.submitter)["submitted"])
        self.assertFalse(bulk.get_batch(batch["id"])["is_paused"])
        self.assertEqual(3, bulk.get_batch(batch["id"])["target_count"])

    def test_pause_fences_prepared_targets_and_keeps_retry_paused(self):
        batch = self.batch(2)
        bulk.materialize_targets(batch["id"])
        prepared = bulk.prepare_targets(batch["id"])
        command = bulk.request_control(batch["id"], request_key="pause-prepared", action="pause", expected_control_revision=1)
        replay = bulk.request_control(batch["id"], request_key="pause-prepared", action="pause", expected_control_revision=1)
        self.assertEqual(command["id"], replay["id"])
        self.assertEqual([], bulk.submit_targets([item["id"] for item in prepared], self.submitter))
        self.assertEqual([], bulk.prepare_targets(batch["id"]))
        retry = bulk.create_round(batch["id"], request_key="retry-paused", source={"view": "current"}, selection={"kind": "all"})
        bulk.freeze_round(retry["id"])
        self.assertTrue(bulk.get_batch(batch["id"])["is_paused"])
        self.assertEqual(0, bulk.process_batch(batch["id"], self.submitter)["submitted"])
        with self.assertRaises(common.BulkError) as stale:
            bulk.request_control(batch["id"], request_key="resume-stale", action="resume", expected_control_revision=1)
        self.assertEqual("control_revision_changed", stale.exception.code)
        with self.assertRaises(common.BulkError) as scoped:
            bulk.request_control(batch["id"], request_key="pause-one-round", action="pause", expected_control_revision=3, round_id=retry["id"])
        self.assertEqual("invalid_control_scope", scoped.exception.code)

    def test_paused_queued_run_waits_while_started_chain_can_finish(self):
        from core.bulk_operations.adapters import submit_chunk
        from core.storage.operations.permits import ClaimUnavailable

        batch = self.batch(2)
        bulk.process_batch(batch["id"], submit_chunk)
        targets = bulk.list_targets(batch["id"])["items"]
        first_run, queued_run = [item["run_id"] for item in targets]
        self.assertEqual("running", store.claim_run(first_run, execution_id="started-before-pause", worker_pid=1)["status"])
        bulk.request_control(batch["id"], request_key="pause-queued", action="pause", expected_control_revision=1)
        with self.assertRaises(ClaimUnavailable) as waiting:
            store.claim_run(queued_run, execution_id="must-wait", worker_pid=1)
        self.assertEqual("batch_paused", waiting.exception.code)
        self.assertEqual("queued", store.get_run(queued_run)["status"])
        with work_facts.transaction_1():
            self.assertIsNotNone(work_facts.paused_queued_run_waits_while_started_chain_can_finish_work_1(first_run))
        store.finish_run(first_run, status="failed", error="隔离测试结束")
        bulk.project_pending()
        detail = bulk.get_batch(batch["id"])
        self.assertTrue(detail["is_paused"])
        self.assertEqual(0, detail["counts"]["cancelled"])
        self.assertEqual(1, detail["counts"]["failed"])
        bulk.request_control(batch["id"], request_key="resume-queued", action="resume", expected_control_revision=2)
        self.assertEqual("running", store.claim_run(queued_run, execution_id="resumed-original-run", worker_pid=1)["status"])
        bulk.request_control(batch["id"], request_key="pause-last-running", action="pause", expected_control_revision=3)
        store.finish_run(queued_run, status="failed", error="隔离测试结束")
        bulk.project_pending()
        ended = bulk.get_batch(batch["id"])
        self.assertEqual("ended", ended["control_state"])
        self.assertFalse(ended["is_paused"])

    def test_paused_batch_can_still_cancel_and_upgrade_old_schema(self):
        batch = self.batch(1)
        with facts.scope_1():
            observed_1 = facts.paused_batch_can_still_cancel_and_upgrade_old_schema_facts_1(batch)
            self.assertIsNotNone(observed_1)
            facts.paused_batch_can_still_cancel_and_upgrade_old_schema_facts_2()
            facts.paused_batch_can_still_cancel_and_upgrade_old_schema_facts_3()
            facts.paused_batch_can_still_cancel_and_upgrade_old_schema_facts_4()
        # Schema upgrade runs at process startup: the prior process's prepared
        # statements must not survive this simulated restart.
        from core.storage import postgres
        lifecycle.close_test_pools()
        lifecycle.reset_bulk_readiness()
        lifecycle.initialize_bulk_store()
        self.assertFalse(bulk.get_batch(batch["id"])["is_paused"])
        bulk.request_control(batch["id"], request_key="pause-after-upgrade", action="pause", expected_control_revision=1)
        command = bulk.request_control(batch["id"], request_key="cancel-paused", action="cancel_not_started", expected_control_revision=2)
        bulk.settle_control(command["id"])
        detail = bulk.get_batch(batch["id"])
        self.assertFalse(detail["is_paused"])
        self.assertEqual(1, detail["counts"]["cancelled"])
        with self.assertRaises(common.BulkError) as ended:
            bulk.request_control(batch["id"], request_key="resume-ended", action="resume", expected_control_revision=3)
        self.assertEqual("batch_not_active", ended.exception.code)

    def test_snapshot_idempotency_and_missing_identity(self):
        ids = self.accounts(2)
        key = uuid.uuid4().hex
        args = dict(
            request_key=key,
            source={"kind": "ids", "ids": [ids[0], ids[0], 999999]},
            operation_key="plan_check",
            config_revision="test-v1",
        )
        first = bulk.create_selection(**args)
        again = bulk.create_selection(**args)
        self.assertEqual(first["id"], again["id"])
        frozen = freeze_account_selection(first["id"])
        self.assertEqual(2, frozen["target_count"])
        targets = bulk.get_selection(first["id"])["targets"]
        self.assertEqual("account_missing", targets[1]["match_evidence"]["reason_code"])
        batch = self.consume(frozen, key="batch-fixed")
        self.assertEqual(batch["id"], self.consume(frozen, key="batch-fixed")["id"])
        with self.assertRaises(common.BulkError):
            self.consume(frozen)
        with facts.scope_1():
            observed_6 = facts.snapshot_idempotency_and_missing_identity_facts_6()
            self.assertEqual(0, observed_6["count"])

    def test_query_limit_and_immutable_members(self):
        self.accounts(5)
        selected = self.selection(query={"limit": 2})
        self.assertEqual(2, selected["target_count"])
        self.accounts(1)
        self.assertEqual(2, freeze_account_selection(selected["id"])["target_count"])
