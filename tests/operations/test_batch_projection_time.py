"""批次起点单向校正、终态时间与无变化汇总的隔离回归。"""

from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from uuid import uuid4

from core import operation_task_store
from tests.operations.support_operation_store import OperationStoreFixture
from tests.storage_support import operations_projection_records as records
from tests.storage_support import record_fixtures
from tests.storage_support.batch_projection_time import refresh_snapshot, sync_legacy_batch
from tests.storage_support.operations_registration_facts import registration_chain_task_id


START = datetime(2026, 10, 15, 12, tzinfo=timezone.utc)
FIRST_END = START + timedelta(minutes=1)
SECOND_END = START + timedelta(minutes=2)


class BatchProjectionTimeTests(OperationStoreFixture):
    def sync_job(self, status, *, created_at=START):
        job = record_fixtures.create_registration_job({
            "job_uuid": str(uuid4()), "batch_id": "registration-time", "batch_size": 3,
            "status": status, "job_type": "registration", "created_at": created_at.isoformat(),
        })
        operation_task_store.sync_registration_job(job)
        task = records.projection_task(registration_chain_task_id(job))
        return job, task["batch_id"]

    def test_job_replay_can_move_start_earlier_but_never_later(self):
        later_job, batch = self.sync_job("running", created_at=FIRST_END)
        self.assertEqual(FIRST_END, records.projection_batch(batch)["created_at"])
        self.sync_job("running", created_at=START)
        self.assertEqual(START, records.projection_batch(batch)["created_at"])
        operation_task_store.sync_registration_job(later_job)
        self.assertEqual(START, records.projection_batch(batch)["created_at"])
        self.sync_job("success", created_at=SECOND_END)
        self.assertEqual(START, records.projection_batch(batch)["created_at"])

    def test_missing_source_time_is_only_a_fallback_on_first_insert(self):
        with patch("core.storage.operations.common._now", return_value=FIRST_END):
            batch = sync_legacy_batch()
        self.assertEqual(FIRST_END, records.projection_batch(batch)["created_at"])
        sync_legacy_batch(created_at=START)
        with patch("core.storage.operations.common._now", return_value=START - timedelta(days=1)):
            sync_legacy_batch()
        self.assertEqual(START, records.projection_batch(batch)["created_at"])

    def test_replaying_same_batch_does_not_create_a_row_version(self):
        batch = sync_legacy_batch(created_at=START)
        before = refresh_snapshot(batch)
        self.assertEqual(batch, sync_legacy_batch(created_at=START))
        self.assertEqual(before, refresh_snapshot(batch))

    def test_child_replay_keeps_creation_type_and_title(self):
        root, batch = self.sync_job("failed")
        for source, expected in (("registration-time", "registration"), ("retry-only", "retry")):
            child = record_fixtures.create_registration_job({
                "job_uuid": str(uuid4()), "batch_id": source, "job_type": "registration_resume",
                "root_job_id": root, "parent_job_id": root, "status": "success",
                "created_at": FIRST_END.isoformat(),
            })
            operation_task_store.sync_registration_job(child)
            operation_task_store.sync_registration_job(child)
            task = records.projection_task(registration_chain_task_id(root, "registration_resume"))
            row = records.projection_batch(task["batch_id"])
            self.assertEqual(expected, row["batch_type"])
            self.assertEqual("注册批次" if expected == "registration" else "注册补跑批次", row["title"])
            self.assertEqual(expected == "registration", task["batch_id"] == batch)

    def test_refresh_skips_physical_write_when_running_and_terminal_totals_are_unchanged(self):
        job, batch = self.sync_job("running")
        running = refresh_snapshot(batch)
        self.assertEqual(("running", 1, None),
                         (running["status"], running["running_count"], running["completed_at"]))
        self.assertEqual(running, refresh_snapshot(batch))
        record_fixtures.update_registration_job(job, {"status": "success"})
        operation_task_store.sync_registration_job(job)
        finished = refresh_snapshot(batch)
        self.assertEqual(("success", 1), (finished["status"], finished["success_count"]))
        self.assertIsNotNone(finished["completed_at"])
        self.assertEqual(finished, refresh_snapshot(batch))

    def test_only_entering_terminal_after_reopen_advances_completion(self):
        job, batch = self.sync_job("success")
        with patch("core.storage.operations.common._now", return_value=FIRST_END):
            self.assertEqual(FIRST_END, refresh_snapshot(batch)["completed_at"])
        with patch("core.storage.operations.common._now", return_value=SECOND_END):
            self.sync_job("success")
            added = refresh_snapshot(batch)
            self.assertEqual((2, FIRST_END), (added["success_count"], added["completed_at"]))
            for new_status, expected_status, completion in (
                ("failed", "partial_success", FIRST_END),
                ("queued", "queued", None),
                ("running", "running", None),
                ("success", "success", SECOND_END),
            ):
                record_fixtures.update_registration_job(job, {"status": new_status})
                operation_task_store.sync_registration_job(job)
                row = refresh_snapshot(batch)
                self.assertEqual((expected_status, completion), (row["status"], row["completed_at"]))

    def test_legacy_source_completion_survives_refresh_and_replay(self):
        batch = sync_legacy_batch(created_at=START, completed_at=FIRST_END)
        records.create_projection_task({
            "task_uuid": "legacy-time", "source_system": "account_action_tasks", "source_id": "1",
            "batch_id": batch, "task_type": "plan_check", "target_type": "account",
            "requested_action": "plan_check", "status": "success",
        })
        self.assertEqual(FIRST_END, refresh_snapshot(batch)["completed_at"])
        sync_legacy_batch(created_at=START, completed_at=SECOND_END)
        self.assertEqual(FIRST_END, records.projection_batch(batch)["completed_at"])
        self.assertEqual(FIRST_END, refresh_snapshot(batch)["completed_at"])

    def test_refresh_does_not_invent_a_time_for_already_terminal_history(self):
        batch = records.create_projection_batch({
            "batch_uuid": "historical", "source_system": "synthetic", "source_id": "no-time",
            "batch_type": "registration", "title": "历史批次", "status": "failed", "skipped_count": 1,
        })
        self.assertIsNone(refresh_snapshot(batch)["completed_at"])
