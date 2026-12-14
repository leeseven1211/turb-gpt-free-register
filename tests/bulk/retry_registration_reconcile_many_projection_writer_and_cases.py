"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from tests.storage_support import retry_registration_reconcile_many_scenario
from tests.storage_support import retry_registration_reconcile_many_facts as facts
from tests.storage_support import registration_retry_transactions as tx
from tests.storage_support import registration_retry_mutations as mutations, registration_retry_observation as observation
from tests.storage_support import native_retry_observation as metrics_observation


class RegistrationReconcileManyTestsPart2:
    def test_projection_writer_and_reconcile_share_queue_then_batch_lock_order(self):
        from concurrent.futures import ThreadPoolExecutor
        import threading
        pairs, batch = self.fixture(1)
        queued, reconcile_started = threading.Event(), threading.Event()
        with facts.scope_1():
            facts.projection_writer_and_reconcile_share_queue_then_batch_lock_order_facts_1(batch)

        def projection_writer():
            retry_registration_reconcile_many_scenario.projection_writer_database_1(batch, queued, reconcile_started)


        with ThreadPoolExecutor(max_workers=1) as pool:
            writer = pool.submit(projection_writer)
            self.assertTrue(queued.wait(10))
            try:
                with tx.scope(), observation.queue_lock_signal(reconcile_started, phase="before_insert"):
                    tx.reconcile(child_task_ids=[pairs[0]["child"]["id"]])
            finally:
                reconcile_started.set()
            writer.result(timeout=10)
        with facts.scope_1():
            observed_3 = facts.projection_writer_and_reconcile_share_queue_then_batch_lock_order_facts_3(batch)
            self.assertEqual(dict(observed_3), {"status": "running", "dirty": True, "worker_id": "isolated-writer"})

    def test_five_hundred_and_one_parent_results_are_written_in_bounded_chunks(self):
        with tx.scope():
            children, parents = mutations.many_handoffs()


            with metrics_observation.measure() as metrics:
                tx.reconcile(child_task_ids=[row["task_id"] for row in children])
            self.assertEqual(max(metrics.payload_sizes), 500)
            self.assertIn(1, metrics.payload_sizes)

            self.assertEqual(tx.waiting_parent_count([row['run_id'] for row in parents]), 501)

    def test_batch_foreign_key_readers_do_not_block_queue_then_batch_reconciliation(self):
        from concurrent.futures import ThreadPoolExecutor
        import threading
        pairs, batch = self.fixture(1)
        foreign_key_locked, queue_locked = threading.Event(), threading.Event()
        with facts.scope_1():
            facts.batch_foreign_key_readers_do_not_block_queue_then_batch_reconciliation_facts_5(batch)

        def concurrent_batch_member():
            retry_registration_reconcile_many_scenario.concurrent_batch_member_database_1(batch, foreign_key_locked, queue_locked)


        with ThreadPoolExecutor(max_workers=1) as pool:
            writer = pool.submit(concurrent_batch_member)
            self.assertTrue(foreign_key_locked.wait(10))
            try:
                with tx.scope(), observation.queue_lock_signal(queue_locked, phase="after_insert"):
                    tx.reconcile(child_task_ids=[pairs[0]["child"]["id"]])
            finally:
                queue_locked.set()
            writer.result(timeout=10)
        with tx.scope():
            self.assertEqual(self.snapshot(pairs[0]["parent"]["run"]["id"])["status"], "waiting")

    def test_legacy_advisory_refresh_and_reconciliation_keep_same_batch_lock_order(self):
        from concurrent.futures import ThreadPoolExecutor
        import threading
        pairs, batch = self.fixture(1)
        advisory_locked, enqueue_ready = threading.Event(), threading.Event()

        def concurrent_legacy_refresh():
            retry_registration_reconcile_many_scenario.concurrent_legacy_refresh_database_1(advisory_locked, batch, enqueue_ready)


        with ThreadPoolExecutor(max_workers=1) as pool:
            writer = pool.submit(concurrent_legacy_refresh)
            self.assertTrue(advisory_locked.wait(10))
            try:
                with tx.scope(), observation.queue_lock_signal(enqueue_ready, phase="legacy_refresh"):
                    batches = tx.reconcile(child_task_ids=[pairs[0]["child"]["id"]])
                    tx.refresh_batches(batches)
            finally:
                enqueue_ready.set()
            writer.result(timeout=10)
