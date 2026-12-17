"""汇总请求的持久性、跨批公平、队列代次与去重复写。"""
from unittest.mock import patch

from core.storage.operations import projection
from tests.operations.support_operation_store import OperationStoreFixture
from tests.storage_support import operations_projection_records as facts
from tests.storage_support import projection_requests as requests
from tests.storage_support import registration_stable_sync as registration
from tests.storage_support.registration_live_projection import current


class ProjectionRequestsTests(OperationStoreFixture):
    def setUp(self):
        super().setUp()
        self.enterContext(patch("core.runtime.execution_access.execution_owner_valid", return_value=True))

    def batch(self, name):
        batch = facts.create_projection_batch({
            "batch_uuid": name, "source_system": "synthetic", "source_id": name,
            "batch_type": "registration", "title": "汇总请求",
        })
        task = facts.create_projection_task({
            "task_uuid": name, "source_system": "synthetic", "source_id": name,
            "batch_id": batch, "task_type": "registration", "target_type": "registration_attempt",
            "requested_action": "registration", "status": "running",
        })
        queue = projection.enqueue_batch_projection(batch, reason="explicit_check")
        return batch, task, queue["id"]

    def test_concurrent_event_and_rollback_preserve_exact_requests(self):
        batch, task, queue = self.batch("atomic")
        requests.append(batch, task, 20, 11, None)
        before = facts.projection_queue(queue)
        with self.assertRaisesRegex(RuntimeError, "提交前中断"):
            requests.merge(interrupt=True)
        self.assertEqual(before, facts.projection_queue(queue))
        self.assertEqual(3, requests.snapshot(batch)["total"])
        self.assertEqual(3, requests.merge(concurrent=(batch, task, 30)))
        self.assertEqual(1, requests.snapshot(batch)["total"])
        row = facts.projection_queue(queue)
        self.assertEqual((20, "explicit_check"), (row["source_version"], row["reason"]))
        self.assertEqual(30, projection.claim_projection()["source_version"])
        self.assertEqual(0, requests.snapshot(batch)["total"])

    def test_busy_queue_skipped_without_stalling_other_batches(self):
        first, task, _ = self.batch("busy")
        second, other, _ = self.batch("ready")
        requests.append(first, task, 12)
        requests.append(second, other, 15)
        with requests.busy_queue(first):
            self.assertEqual(1, requests.merge())
        self.assertEqual(0, requests.snapshot(second)["total"])
        self.assertEqual(1, requests.snapshot(first)["total"])
        self.assertEqual(1, requests.merge())

    def test_running_worker_preserves_new_work_and_first_request_time(self):
        batch, task, queue = self.batch("running")

        def new_work(claimed):
            requests.append(batch, task, 7, 9, 8)
            first = requests.snapshot(batch)["first"]
            self.assertEqual(3, requests.merge())
            row = facts.projection_queue(queue)
            self.assertTrue(row["dirty"])
            self.assertEqual(first, row["dirty_requested_at"])
            self.assertEqual(9, row["source_version"])

        with patch.object(projection, "_project_claimed_batch", side_effect=new_work):
            self.assertEqual("queued", projection.run_projection_once()["status"])
        self.assertEqual(2, projection.claim_projection()["attempts"])

    def test_older_or_unversioned_request_cannot_break_backoff(self):
        batch, task, queue = self.batch("failed")
        requests.append(batch, task, 12)
        with self.assertLogs(projection.logger, level="ERROR"), patch.object(
            projection, "_project_claimed_batch", side_effect=RuntimeError("投影中断"),
        ):
            self.assertEqual("failed", projection.run_projection_once()["status"])
        failed = facts.projection_queue(queue)
        requests.append(batch, task, 10, 12, None)
        self.assertEqual(3, requests.merge())
        self.assertEqual(failed, facts.projection_queue(queue))
        requests.append(batch, task, 13)
        self.assertEqual(13, projection.claim_projection()["source_version"])

    def test_bulk_terminal_sync_converges_without_rewriting_unchanged_rows(self):
        jobs = registration.create_jobs(5)
        for job in jobs:
            registration.prepare(job, status="success", completed_at="2026-12-10T12:00:00Z")
            projection.sync_registration_job(job)
        task = current(jobs[0])
        batch = task["batch_id"]
        self.assertEqual(5, requests.snapshot(batch)["total"])
        before = requests.versions(task["id"])
        projection.sync_registration_job(jobs[0])
        self.assertEqual(before, requests.versions(task["id"]))
        result = projection.run_projection_once()
        self.assertEqual("succeeded", result["status"])
        self.assertEqual(0, requests.snapshot(batch)["total"])
        self.assertEqual(5, facts.projection_batch(batch)["success_count"])
        self.assertIsNone(projection.claim_projection())

    def test_busy_batch_alone_does_not_block_other_claims(self):
        from tests.storage_support.registration_live_projection import block_shared_row

        first, task, _ = self.batch("busy")
        second, other, _ = self.batch("ready")
        requests.append(first, task, 1)
        requests.append(second, other, 2)
        with block_shared_row("batch", first):
            self.assertEqual(second, projection.claim_projection()["batch_id"])
        self.assertEqual(first, projection.claim_projection()["batch_id"])

    def test_explicit_reconcile_survives_new_requests_while_running(self):
        batch, task, queue = self.batch("explicit")

        def incoming(claimed):
            requests.append(batch, task, 3)
            self.assertEqual(1, requests.merge())
            self.assertEqual("explicit_check", facts.projection_queue(queue)["reason"])
            projection.enqueue_batch_projection(batch, reason="reconcile")
            requests.append(batch, task, 4)
            self.assertEqual(1, requests.merge())

        with patch.object(projection, "_project_claimed_batch", side_effect=incoming):
            self.assertEqual("queued", projection.run_projection_once()["status"])
        self.assertEqual("reconcile", projection.claim_projection()["reason"])

    def test_unmerged_requests_remain_visible_without_read_side_writes(self):
        from core import operation_task_store

        batch, task, _ = self.batch("visibility")
        self.assertEqual("succeeded", projection.run_projection_once()["status"])
        self.assertFalse(operation_task_store.list_batches()[0]["projection_delayed"])
        requests.append(batch, task, 7)
        row = operation_task_store.list_batches()[0]
        self.assertTrue(row["projection_delayed"])
        self.assertEqual(("queued", "queued"), (row["projection_status"], row["projection_queue_status"]))
        self.assertGreaterEqual(row["projection_lag_ms"], 0)
        self.assertEqual(1, requests.snapshot(batch)["total"])
        self.assertEqual("succeeded", projection.run_projection_once()["status"])
        self.assertFalse(operation_task_store.list_batches()[0]["projection_delayed"])

    def test_bounded_merges_never_lose_an_earlier_id_committed_late(self):
        batch, task, queue = self.batch("bounded")
        with requests.uncommitted_request(batch, task, 1):
            requests.append(batch, task, *range(2, 1702))
            self.assertEqual(1700, requests.snapshot(batch)["total"])
            for merged, remaining in ((500, 1200), (500, 700), (500, 200), (200, 0)):
                self.assertEqual(merged, requests.merge())
                self.assertEqual(remaining, requests.snapshot(batch)["total"])
                self.assertEqual(1701 - remaining, facts.projection_queue(queue)["source_version"])
        self.assertEqual(1, requests.snapshot(batch)["total"])
        self.assertEqual(1, requests.merge())
        self.assertEqual(1701, facts.projection_queue(queue)["source_version"])
        self.assertEqual(0, requests.snapshot(batch)["total"])

    def test_queue_lease_and_retry_use_database_time_despite_worker_clock_skew(self):
        from datetime import datetime, timedelta, timezone
        from core.storage.operations import common

        # 生产者时钟快会使刚入队的任务无法领取，消费者时钟慢会使新租约立即过期。
        now = datetime.now(timezone.utc)
        with patch.object(common, "_now", return_value=now + timedelta(hours=1)):
            batch, task, queue = self.batch("skew")

        def add_during_claim(claimed):
            self.assertEqual("first", claimed["worker_id"])
            self.assertIsNone(projection.claim_projection(worker_id="second"))
            requests.append(batch, task, 10)
            self.assertEqual(1, requests.merge())
            clock.return_value = now + timedelta(hours=1)

        with (patch.object(common, "_now", return_value=now - timedelta(hours=1)) as clock,
              patch.object(projection, "_project_claimed_batch", side_effect=add_during_claim)):
            first = projection.run_projection_once(worker_id="first")
            self.assertIsNotNone(first)
            self.assertEqual("queued", first["status"])
        with (patch.object(common, "_now", return_value=now - timedelta(hours=1)),
              patch.object(projection, "_project_claimed_batch", side_effect=RuntimeError("模拟投影失败")),
              self.assertLogs(projection.logger, level="ERROR")):
            second = projection.run_projection_once(worker_id="second")
            self.assertIsNotNone(second)
            self.assertEqual("failed", second["status"])
        row = facts.projection_queue(queue)
        self.assertEqual(timedelta(seconds=5), row["available_at"] - row["updated_at"])
        self.assertEqual(row["available_at"], facts.projection_batch(batch)["projection_next_retry_at"])
        self.assertIsNone(projection.claim_projection(worker_id="third"))
