"""结算恢复的 PostgreSQL 事务和并发回归。"""
from __future__ import annotations
import os
import uuid
from unittest.mock import patch
from core.storage.operations import common, permits, recovery, settlements
from core.storage.operations import bulk, bulk_schema
from core.storage.operations import store
from core.storage import postgres
from psycopg.rows import dict_row
from tests.operations.support_recovery_postgres import RecoveryPostgresFixture
from tests.storage_support import record_fixtures
from tests.storage_support import settlement_recovery_postgres_scenario
from tests.storage_support import settlement_recovery_postgres_facts as facts
from tests.storage_support import bulk_lifecycle_facts as lifecycle


if os.getenv("SETTLEMENT_DB_TESTS") == "1":
    class SettlementRecoveryPostgresTests(RecoveryPostgresFixture):
        def test_deleted_stopped_task_releases_account_for_next_run_without_rewriting_result(self):
            from core.storage import records

            account_id = record_fixtures.seed_accounts([{"email": "stopped-lock@example.test"}])[0]
            old_task = store.create_runtime_task(
                task_type="live_check", account_id=account_id,
                email="stopped-lock@example.test", trigger="test")
            ticket = self._admit_account_task(old_task)["settlement_ticket"]
            store.terminate_run(ticket["run_id"], reason="测试管理终止后进程退出")
            store.delete_tasks([old_task["id"]])
            before = self._facts(ticket)[0]
            waiting = store.create_runtime_task(
                task_type="token_refresh", account_id=account_id,
                email="stopped-lock@example.test", trigger="test")
            self.assertEqual(["account_busy"], self._admit_account_task(waiting)["blocked_by"])

            recovery.recover_participating_executions()
            recovery.recover_participating_executions()

            after, permit, interrupted_events = self._facts(ticket)
            self.assertIsNotNone(permit["released_at"])
            self.assertEqual(before, after, "回收许可不能改写已有终态和业务结果")
            self.assertEqual(0, interrupted_events)
            proof = settlements.read_disposition(ticket, domain=self.domain)
            self.assertEqual("stopped", proof["result"]["status"])
            self.assertFalse(proof["result"]["original_intent_committed"])
            self.assertEqual([], self._admit_account_task(waiting)["blocked_by"])

        def test_terminal_resources_keep_permit_until_exact_release_then_recover(self):
            ticket = self._claim_dead(resource=True)
            store.terminate_run(ticket["run_id"], reason="测试未释放资源的停止任务")
            before = self._facts(ticket)[0]
            recovery.recover_participating_executions()
            proof = settlements.read_disposition(ticket, domain=self.domain)
            self.assertIsNotNone(proof)
            self.assertEqual("cleanup_pending", proof["result"]["resource_disposition"])
            self.assertIsNone(self._facts(ticket)[1]["released_at"])
            resource_id = settlement_recovery_postgres_scenario.terminal_resources_keep_permit_until_exact_release_then_recover_database_9(ticket)
            store.release_resource(resource_id)

            recovery.recover_participating_executions()

            self.assertIsNotNone(self._facts(ticket)[1]["released_at"])
            self.assertEqual(before, self._facts(ticket)[0])
            self.assertEqual(proof, settlements.read_disposition(ticket, domain=self.domain))

        def test_terminal_recovery_preserves_success_failure_and_remote_unknown_results(self):
            for status in ("success", "failed", "attention_required"):
                with self.subTest(status=status):
                    ticket = self._claim_dead(remote=status == "attention_required")
                    store.finish_run(
                        ticket["run_id"], status=status, message="测试已落库终态",
                        result_summary={"outcome": "request_unknown"} if status == "attention_required" else {})
                    before = self._facts(ticket)[0]

                    recovery.recover_participating_executions()

                    after, permit, _ = self._facts(ticket)
                    self.assertIsNotNone(permit["released_at"])
                    self.assertEqual(before, after)
                    self.assertEqual(status, settlements.read_disposition(
                        ticket, domain=self.domain)["result"]["status"])

        def test_terminal_without_authoritative_event_does_not_release(self):
            ticket = self._claim_dead()
            settlement_recovery_postgres_scenario.terminal_without_authoritative_event_does_not_release_database_2(ticket)

            recovery.recover_participating_executions()

            self.assertIsNone(self._facts(ticket)[1]["released_at"])
            self.assertIsNone(settlements.read_disposition(ticket, domain=self.domain))

        def test_terminal_with_live_owner_or_replaced_execution_keeps_permit(self):
            for changed in ("live_owner", "execution"):
                with self.subTest(changed=changed):
                    ticket = self._claim_dead()
                    store.terminate_run(ticket["run_id"], reason="测试执行身份保护")
                    if changed == "execution":
                        with postgres.connect() as conn, conn.cursor() as cur:
                            cur.execute(f"UPDATE {common._table('operation_runs')} SET execution_id='successor' WHERE id=%s",
                                        (ticket["run_id"],))
                        recovery.recover_participating_executions()
                    else:
                        with patch.object(permits, "owner_liveness", return_value="alive"):
                            recovery.recover_participating_executions()
                    self.assertIsNone(self._facts(ticket)[1]["released_at"])
                    self.assertIsNone(settlements.read_disposition(ticket, domain=self.domain))

        def test_dead_no_receipt_recovers_once_with_default_stale(self):
            ticket = self._claim_dead()
            recovery.recover_participating_executions()
            recovery.recover_participating_executions()
            run, permit, events = self._facts(ticket)
            self.assertEqual("interrupted", run["status"])
            self.assertIsNotNone(permit["released_at"])
            self.assertEqual(1, events)
            proof = settlements.read_disposition(ticket, domain=self.domain)
            self.assertFalse(proof["result"]["original_intent_committed"])
            self.assertEqual("no_blocking_resources", proof["result"]["resource_disposition"])

        def test_unknown_resource_records_disposition_but_retains_capacity(self):
            ticket = self._claim_dead(resource=True, remote=True)
            recovery.recover_participating_executions()
            run, permit, events = self._facts(ticket)
            self.assertEqual("attention_required", run["status"])
            self.assertEqual("request_unknown", run["result_summary"]["outcome"])
            self.assertIsNone(permit["released_at"])
            self.assertEqual(1, events)
            self.assertTrue(settlements.cleanup_blocks_permit(
                ticket["permit_id"], ticket["execution_id"], domain=self.domain))

        def test_fresh_heartbeat_keeps_original_running_and_permit(self):
            ticket = self._claim_dead(age=899)
            recovery.recover_participating_executions(stale_after_seconds=1)
            run, permit, events = self._facts(ticket)
            self.assertEqual("running", run["status"])
            self.assertIsNone(permit["released_at"])
            self.assertEqual(0, events)

        def test_release_failure_then_terminal_disposition_readback(self):
            ticket = self._claim_dead()
            with patch.object(permits, "release", return_value=False):
                recovery.recover_participating_executions()
            run, permit, events = self._facts(ticket)
            self.assertEqual("interrupted", run["status"])
            self.assertIsNone(permit["released_at"])
            recovery.recover_participating_executions()
            _, permit, events = self._facts(ticket)
            self.assertIsNotNone(permit["released_at"])
            self.assertEqual(1, events)

        def test_managed_recovery_after_ready_domain_drift_locks_exact_target_and_emits_once(self):
            from core.storage import records
            from tests.bulk.test_bulk_storage import BulkStorageTests
            lifecycle.reset_bulk_readiness()
            lifecycle.initialize_bulk_store()
            account_id = record_fixtures.create_account({"email": "managed-recovery@example.test"})
            with patch("core.bulk_operations.catalog.capture_settings",
                       return_value={"config_revision": "test-v1", "effective_settings": {}}):
                selection = bulk.create_selection(
                    request_key=uuid.uuid4().hex, source={"kind": "ids", "ids": [account_id]},
                    operation_key="plan_check", parameters={}, config_revision="test-v1")
                selection = bulk.freeze_selection(selection["id"])
                batch = bulk.create_batch(
                    request_key=uuid.uuid4().hex, selection_id=selection["id"], selection_revision=1,
                    operation_key="plan_check", parameters={}, config_revision="test-v1", max_concurrency=1)
                bulk.process_batch(batch["id"], lambda conn, targets, context:
                                   BulkStorageTests.submitter(self, conn, targets, context))
            with facts.scope_1():
                facts.managed_recovery_after_ready_domain_drift_locks_exact_target_and_emits_once_facts_1(batch)
                observed_2 = facts.managed_recovery_after_ready_domain_drift_locks_exact_target_and_emits_once_facts_2(batch)
                task = dict(observed_2)
            ticket = self._claim_dead(task=task)
            target_id = int(task["target_round_id"])
            with facts.scope_1():
                observed_4 = facts.managed_recovery_after_ready_domain_drift_locks_exact_target_and_emits_once_facts_4(target_id)
                before = int(observed_4["source_revision"])
            with patch.object(bulk_schema, "_READY_KEY", "different-domain-is-now-ready"):
                recovery.recover_participating_executions()
                recovery.recover_participating_executions()
            run, permit, events = self._facts(ticket)
            self.assertEqual("interrupted", run["status"])
            self.assertIsNotNone(permit["released_at"])
            self.assertEqual(1, events)
            with facts.scope_1():
                observed_6 = facts.managed_recovery_after_ready_domain_drift_locks_exact_target_and_emits_once_facts_6(target_id)
                self.assertEqual(before + 1, int(observed_6["source_revision"]))
                observed_7 = facts.managed_recovery_after_ready_domain_drift_locks_exact_target_and_emits_once_facts_7(before, target_id)
                self.assertEqual(1, observed_7["count"])

        def test_unmanaged_recovery_waits_for_run_without_holding_task(self):
            import threading
            ticket = self._claim_dead()
            started, done = threading.Event(), threading.Event()
            errors = []
            native_lock = settlements._lock_origin

            def lock_origin(*args, **kwargs):
                started.set()
                return native_lock(*args, **kwargs)

            def recover():
                try:
                    recovery.recover_participating_executions()
                except BaseException as exc:
                    errors.append(exc)
                finally:
                    done.set()

            worker = threading.Thread(target=recover, name="test-unmanaged-recovery-order", daemon=True)
            with patch.object(settlements, "_lock_origin", side_effect=lock_origin):
                with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
                    cur.execute(f"SELECT id FROM {common._table('operation_runs')} WHERE id=%s FOR UPDATE",
                                (ticket["run_id"],))
                    worker.start()
                    self.assertTrue(started.wait(2))
                    self.assertFalse(done.wait(0.1))
                    # A native cancellation already holding Run must still be
                    # able to take Task; reversed recovery would block this.
                    cur.execute("SET LOCAL lock_timeout='500ms'")
                    cur.execute(f"SELECT id FROM {common._table('operation_tasks')} WHERE id=%s FOR UPDATE",
                                (ticket["task_id"],))
                worker.join(timeout=5)
            self.assertFalse(worker.is_alive())
            self.assertEqual([], errors)
            self.assertEqual("interrupted", self._facts(ticket)[0]["status"])
