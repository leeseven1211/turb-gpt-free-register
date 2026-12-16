"""真实 PostgreSQL 下的领取代次、连续失败和首次入队锁序。"""

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from core.storage.operations import projection
from tests.operations.support_operation_store import OperationStoreFixture
from tests.storage_support import operations_projection_records as records
from tests.storage_support import projection_queue_orm_verification as support


class ProjectionQueueOwnershipTests(OperationStoreFixture):
    def setUp(self):
        super().setUp()
        self.enterContext(patch("core.runtime.execution_access.execution_owner_valid", return_value=True))
        self.batch = records.create_projection_batch({
            "batch_uuid": "projection-test", "source_system": "synthetic", "source_id": "test",
            "batch_type": "account_action", "title": "合成队列批次", "status": "running",
        })

    def other_batch(self):
        return records.create_projection_batch({
            "batch_uuid": "other-queue", "source_system": "synthetic", "source_id": "other",
            "batch_type": "account_action", "title": "另一批次", "status": "running",
        })

    def test_expired_row_locked_elsewhere_does_not_block_available_batch(self):
        projection.enqueue_batch_projection(self.batch)
        original = projection.claim_projection(worker_id="expired")
        support.expire_running_queue(original["id"])
        other = projection.enqueue_batch_projection(self.other_batch())
        claimed = support.claim_while_expired_row_is_locked(original["id"])
        self.assertEqual(other["id"], claimed["id"])
        self.assertEqual(original["id"], projection.claim_projection()["id"])

    def test_reclaim_does_not_rewrite_unselected_expired_rows(self):
        projection.enqueue_batch_projection(self.batch)
        first = projection.claim_projection(worker_id="first")
        projection.enqueue_batch_projection(self.other_batch())
        second = projection.claim_projection(worker_id="second")
        support.expire_running_queue(first["id"])
        support.expire_running_queue(second["id"])
        before = records.projection_queue(second["id"])
        self.assertEqual(first["id"], projection.claim_projection()["id"])
        self.assertEqual(before, records.projection_queue(second["id"]))
        self.assertEqual(second["id"], projection.claim_projection()["id"])

    def test_legacy_running_without_start_can_be_reclaimed(self):
        projection.enqueue_batch_projection(self.batch)
        previous = projection.claim_projection(worker_id="legacy")
        support.legacy_running_queue(previous["id"])
        replacement = projection.claim_projection(worker_id="new")
        self.assertIsNotNone(replacement)
        self.assertEqual((previous["id"], 2), (replacement["id"], replacement["attempts"]))

    def test_commit_fence_locks_only_current_queue_until_outer_commit(self):
        projection.enqueue_batch_projection(self.batch)
        claimed = projection.claim_projection(worker_id="same")
        self.assertEqual((True, False), support.stage_locks_before_commit(claimed))
        self.assertEqual("busy", support.finish_stage_while_queue_locked(claimed))
        support.expire_running_queue(claimed["id"])
        replacement = projection.claim_projection(worker_id="same")
        self.assertIsNone(support.stage_locks_before_commit(claimed))
        self.assertEqual((True, False), support.stage_locks_before_commit(replacement))

    def test_commit_fence_checks_wall_clock_even_when_transaction_started_earlier(self):
        queue = projection.enqueue_batch_projection(self.batch)
        claimed = support.claim_due_stage(queue["id"])
        self.assertIsNotNone(claimed)
        self.assertFalse(support.stage_lease_expires_mid_transaction(claimed))
        replacement = projection.claim_projection()
        self.assertEqual((claimed["id"], 2), (replacement["id"], replacement["attempts"]))

    def test_dirty_replay_yields_to_an_older_ready_batch(self):
        other = self.other_batch()
        projection.enqueue_batch_projection(self.batch)

        def more_events(claimed):
            projection.enqueue_batch_projection(other)
            projection.enqueue_batch_projection(self.batch)

        with patch.object(projection, "_project_claimed_batch", side_effect=more_events):
            self.assertEqual("queued", projection.run_projection_once()["status"])
        self.assertEqual(other, projection.claim_projection()["batch_id"])
        self.assertEqual(self.batch, projection.claim_projection()["batch_id"])

    def test_merging_new_requests_does_not_move_queue_to_the_back(self):
        other = self.other_batch()
        projection.enqueue_batch_projection(other)
        projection.enqueue_batch_projection(self.batch)
        projection.enqueue_batch_projection(other)
        self.assertEqual(other, projection.claim_projection()["batch_id"])

    def assert_stale_result_ignored(self, *, fail=False, replace_worker_only=False):
        queue_id = projection.enqueue_batch_projection(self.batch)["id"]
        before = {}

        def replace_claim(claimed):
            if replace_worker_only:
                support.reassign_worker(queue_id)
            else:
                support.expire_running_queue(queue_id)
                replacement = projection.claim_projection(worker_id=claimed["worker_id"])
                self.assertEqual((queue_id, 2), (replacement["id"], replacement["attempts"]))
            projection.enqueue_batch_projection(self.batch, reason="late-event")
            before["queue"] = records.projection_queue(queue_id)
            before["batch"] = records.projection_batch(self.batch)
            if fail:
                raise RuntimeError("过期消费者故障")

        with patch.object(projection, "_project_claimed_batch", side_effect=replace_claim):
            result = projection.run_projection_once(worker_id="same-worker")
        self.assertTrue(before["queue"]["dirty"])
        self.assertEqual(before["queue"], records.projection_queue(queue_id))
        self.assertEqual(before["batch"], records.projection_batch(self.batch))
        self.assertIsNone(result)

    def test_reclaimed_by_same_worker_ignores_late_completion(self):
        self.assert_stale_result_ignored()

    def test_reclaimed_by_same_worker_ignores_late_failure(self):
        with self.assertLogs(projection.logger, level="ERROR"):
            self.assert_stale_result_ignored(fail=True)

    def test_current_generation_does_not_authorize_another_worker(self):
        self.assert_stale_result_ignored(replace_worker_only=True)

    def fail_once(self):
        with self.assertLogs(projection.logger, level="ERROR"), patch.object(
            projection, "_project_claimed_batch", side_effect=RuntimeError("投影中断")
        ):
            result = projection.run_projection_once(worker_id="retry-worker")
        row = records.projection_queue(result["id"])
        self.assertEqual("failed", row["status"])
        self.assertEqual(row["available_at"], records.projection_batch(row["batch_id"])["projection_next_retry_at"])
        return row["attempts"], row["available_at"] - row["updated_at"]

    def test_success_resets_backoff_but_preserves_lifetime_attempts(self):
        queue_id = projection.enqueue_batch_projection(self.batch)["id"]
        self.assertEqual((1, timedelta(seconds=5)), self.fail_once())
        records.make_projection_retry_due(queue_id)
        self.assertEqual((2, timedelta(seconds=10)), self.fail_once())
        records.make_projection_retry_due(queue_id)
        with patch.object(projection, "_project_claimed_batch", return_value=None):
            self.assertEqual("succeeded", projection.run_projection_once()["status"])
        projection.enqueue_batch_projection(self.batch)
        self.assertEqual((4, timedelta(seconds=5)), self.fail_once())

    def test_v6_upgrade_preserves_large_attempts_and_starts_new_failure_streak(self):
        queue_id = projection.enqueue_batch_projection(self.batch)["id"]
        support.upgrade_v6_queue(queue_id)
        self.assertEqual((1023, timedelta(seconds=5)), self.fail_once())

    def test_unversioned_enqueue_cannot_bypass_retry_delay(self):
        queue = projection.enqueue_batch_projection(self.batch, reason="refresh")
        self.fail_once()
        failed = records.projection_queue(queue["id"])
        batch = records.projection_batch(self.batch)
        for reason in ("refresh", "resync"):
            result = projection.enqueue_batch_projection(self.batch, reason=reason)
            self.assertEqual("failed", result["status"])
            self.assertEqual(failed, records.projection_queue(queue["id"]))
            self.assertEqual(batch, records.projection_batch(self.batch))

    def test_only_newer_pending_versions_across_sources_can_wake_failed_queue(self):
        def enqueue(version, source_id="job-1"):
            return projection.enqueue_batch_projection(
                self.batch, source_system="registration_jobs", source_id=source_id, source_version=version,
            )

        queue = enqueue("10")
        enqueue("9")
        self.fail_once()
        failed = records.projection_queue(queue["id"])
        for value in (None, "10", "9", "bad", "-1", "0", "9223372036854775808"):
            self.assertEqual("failed", enqueue(value)["status"])
            self.assertEqual(failed, records.projection_queue(queue["id"]))
        self.assertEqual("queued", enqueue("100")["status"])
        self.assertEqual((2, timedelta(seconds=10)), self.fail_once())
        failed = records.projection_queue(queue["id"])
        for value in (None, "90", "100"):
            self.assertEqual("failed", enqueue(value, "job-2")["status"])
            self.assertEqual(failed, records.projection_queue(queue["id"]))
        self.assertEqual("queued", enqueue("101", "job-2")["status"])
        self.assertEqual(101, enqueue(None, "job-1")["source_version"])
        self.assertEqual(101, enqueue("90", "job-2")["source_version"])
        self.assertEqual("queued", records.projection_batch(self.batch)["projection_status"])

    def test_parent_completion_does_not_cancel_failed_queue_backoff(self):
        queue = projection.enqueue_batch_projection(self.batch)
        self.fail_once()
        failed = records.projection_queue(queue["id"])
        batch = records.projection_batch(self.batch)
        support.enqueue_parent_completion(self.batch)
        self.assertEqual(failed, records.projection_queue(queue["id"]))
        self.assertEqual(batch, records.projection_batch(self.batch))

    def test_wait_starts_at_oldest_pending_event_and_advances_on_dirty_replay(self):
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        queue = projection.enqueue_batch_projection(self.batch, requested_at=start)
        projection.enqueue_batch_projection(self.batch, requested_at=start + timedelta(seconds=1))
        self.assertEqual(start, records.projection_queue(queue["id"])["requested_at"])
        self.assertEqual(start, records.projection_batch(self.batch)["projection_requested_at"])

        def late_events(claimed):
            projection.enqueue_batch_projection(self.batch, requested_at=start + timedelta(seconds=2))
            projection.enqueue_batch_projection(self.batch, requested_at=start + timedelta(seconds=3))

        with patch.object(projection, "_project_claimed_batch", side_effect=late_events):
            self.assertEqual("queued", projection.run_projection_once()["status"])
        self.assertEqual(start + timedelta(seconds=2), records.projection_queue(queue["id"])["requested_at"])
        self.assertEqual(start + timedelta(seconds=2), records.projection_batch(self.batch)["projection_requested_at"])
        with patch.object(projection, "_project_claimed_batch", return_value=None):
            self.assertEqual("succeeded", projection.run_projection_once()["status"])
        projection.enqueue_batch_projection(self.batch, requested_at=start + timedelta(seconds=4))
        self.assertEqual(start + timedelta(seconds=4), records.projection_queue(queue["id"])["requested_at"])

    def test_sync_and_first_enqueue_coalesce_without_deadlock(self):
        first, second = support.concurrent_first_enqueue(self.batch)
        self.assertEqual(first["id"], second["id"])
        claim = projection.claim_projection(worker_id="first-worker")
        self.assertEqual((first["id"], "concurrent", 1), (claim["id"], claim["reason"], claim["attempts"]))
        self.assertIsNone(projection.claim_projection(worker_id="other-worker"))

    def test_parent_completion_preserves_oldest_request_during_projection(self):
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        queue = projection.enqueue_batch_projection(self.batch, requested_at=start)
        projection.claim_projection(worker_id="slow-worker")
        support.enqueue_parent_completion(self.batch)
        row = records.projection_queue(queue["id"])
        self.assertEqual(start, row["requested_at"])
        self.assertEqual(start, records.projection_batch(self.batch)["projection_requested_at"])
        self.assertTrue(row["dirty"])
        self.assertIsNotNone(row["dirty_requested_at"])

    def test_parent_completion_preserves_ready_queue_position(self):
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        queue = projection.enqueue_batch_projection(self.batch, requested_at=start, source_version="109")
        support.enqueue_parent_completion(self.batch)
        self.assertEqual(start, records.projection_queue(queue["id"])["available_at"])
        self.assertEqual(109, records.projection_queue(queue["id"])["source_version"])

    def registration_queue(self, status):
        from core import db
        from core.storage import registration
        from core.storage.operations import store

        job = db.create_job("outlook", batch_id="first-request", batch_index=1, batch_size=1,
                            batch_workers=1, data={"config_snapshot": {"registration_driver": "protocol_oss_2"}})
        db.update_job(job["id"], email="projection@example.test", status=status)
        if status == "failed":
            registration.finish_run(registration.list_runs(job["attempt_id"])[0]["id"], status="failed")
        task = store.find_task_by_source("registration_jobs", str(job["id"]), include_runs=True)
        queue = projection.enqueue_batch_projection(task["batch_id"], source_version="110")
        return job["id"], records.projection_queue(queue["id"])

    def test_bulk_stop_preserves_oldest_request(self):
        from core.storage.registration import batch_stop

        job_id, before = self.registration_queue("running")
        stopped = batch_stop.request_stops([job_id], active_job_ids=set(), now_iso=datetime.now(timezone.utc).isoformat())
        self.assertEqual("stopped", stopped[job_id]["status"])
        self.assertEqual(before["available_at"], records.projection_queue(before["id"])["available_at"])
        self.assertEqual(before["requested_at"], records.projection_queue(before["id"])["requested_at"])
        self.assertEqual(before["requested_at"], records.projection_batch(before["batch_id"])["projection_requested_at"])

    def test_bulk_stop_without_pending_version_keeps_failed_queue_backoff(self):
        from core.storage.registration import batch_stop

        job_id, before = self.registration_queue("running")
        self.fail_once()
        failed = records.projection_queue(before["id"])
        batch_stop.request_stops([job_id], active_job_ids=set(), now_iso=datetime.now(timezone.utc).isoformat())
        self.assertEqual(failed, records.projection_queue(before["id"]))
        self.assertEqual("failed", records.projection_batch(before["batch_id"])["projection_status"])

    def test_bulk_retry_without_pending_version_keeps_failed_queue_backoff(self):
        from core.registration import retry_wave
        from core.storage.registration import bulk_retry

        job_id, before = self.registration_queue("failed")
        self.fail_once()
        failed = records.projection_queue(before["id"])
        wave = retry_wave.prepare({1: job_id})
        self.assertTrue(bulk_retry.admit(wave.admissions)[job_id][1])
        self.assertEqual(failed, records.projection_queue(before["id"]))
        self.assertEqual("failed", records.projection_batch(before["batch_id"])["projection_status"])

    def test_bulk_retry_preserves_oldest_request(self):
        from core.registration import retry_wave
        from core.storage.registration import bulk_retry

        job_id, before = self.registration_queue("failed")
        wave = retry_wave.prepare({1: job_id})
        self.assertEqual(1, len(wave.admissions))
        self.assertTrue(bulk_retry.admit(wave.admissions)[job_id][1])
        self.assertEqual(before["available_at"], records.projection_queue(before["id"])["available_at"])
        self.assertEqual(110, records.projection_queue(before["id"])["source_version"])
        self.assertEqual(before["requested_at"], records.projection_queue(before["id"])["requested_at"])
        self.assertEqual(before["requested_at"], records.projection_batch(before["batch_id"])["projection_requested_at"])
