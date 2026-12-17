"""注册任务一次领取、一次收口，保留真实许可代次及失败恢复。"""
from unittest.mock import patch

from core import db
from core.storage.registration import admission
from tests.storage_support import job_source_writes, record_fixtures
from tests.storage_support import registration_atomic_writes as fixture
from tests.storage_support.registration_dispatch_facts import permit_and_request_counts
from tests.support_pg import PostgresTestCase


class RegistrationAtomicWriteTests(PostgresTestCase):
    def setUp(self):
        fixture.initialize()
        self.job = record_fixtures.create_registration_job({
            "status": "pending", "job_type": "registration", "account_id": 73,
            "batch_id": "sample", "email": "fixture@example.invalid",
            "concurrency_blocked_by": ["type_capacity"], "error_message": "旧线路错误",
            "config_snapshot": {"registration_driver": "protocol_oss_2"},
        })

    def snapshot(self):
        return record_fixtures.snapshot_registration_job(self.job, include_version=True)

    def test_admit_returns_full_current_row_and_drops_late_denial(self):
        original = self.snapshot()
        admission.record_blocked_reasons(self.job, ["type_capacity"])
        self.assertEqual(original, self.snapshot())
        admission.record_blocked_reasons(self.job, ["global_capacity"])
        self.assertEqual(["global_capacity"], self.snapshot()["concurrency_blocked_by"])
        with fixture.capture_writes() as observed:
            result = fixture.admit(self.job)
        self.addCleanup(fixture.release, result)
        self.assertEqual(["领取", "待办"], observed)
        self.assertEqual([{}], job_source_writes.pending_payloads(self.job))
        row = result["claimed_run"]
        self.assertEqual(db.get_job(self.job), row)
        self.assertEqual(("running", [], 73, result["execution_id"]),
                         (row["status"], row["concurrency_blocked_by"], row["account_id"], row["execution_id"]))
        self.assertEqual(original["config_snapshot"], row["config_snapshot"])
        claimed = self.snapshot()
        admission.record_blocked_reasons(self.job, ["global_capacity"])
        self.assertEqual(claimed, self.snapshot())
        second = fixture.admit(self.job, owner="second")
        self.assertEqual(["global_capacity", "execution_active"], second["blocked_by"])

    def test_missing_cursor_and_duplicate_identity_without_scope(self):
        fixture.reset_cursor()
        self.assertIsNone(fixture.cursor_snapshot())
        result = fixture.admit(self.job, with_scopes=False)
        self.addCleanup(fixture.release, result)
        self.assertIsNotNone(fixture.cursor_snapshot())
        second = fixture.admit(self.job, owner="second")
        self.assertEqual(["execution_active"], second["blocked_by"])
        self.assertEqual([{}], job_source_writes.pending_payloads(self.job))

    def test_same_batch_preserves_cursor_version_and_next_batch_moves_it(self):
        prior = None
        for owner, batch in (("one", "sample"), ("two", "sample"), ("three", "next")):
            job = record_fixtures.create_registration_job({"status": "pending", "batch_id": batch})
            result = fixture.admit(job, owner=owner, batch_key=f"registration:{batch}")
            self.assertTrue(fixture.release(result))
            current = fixture.cursor_snapshot()
            if prior is not None:
                self.assertEqual(batch == "sample", prior == current)
            self.assertEqual(f"registration:{batch}", current[1][current[0]])
            prior = current

    def test_permit_failure_rolls_back_claim_clear_and_pending(self):
        before = self.snapshot()
        with fixture.capture_writes(reject_permit=True), self.assertRaisesRegex(RuntimeError, "注入许可写入中断"):
            fixture.admit(self.job)
        self.assertEqual(before, self.snapshot())
        self.assertEqual([], job_source_writes.pending_payloads(self.job))
        self.assertFalse(any(permit_and_request_counts().values()))

    def test_stale_claim_has_no_notification_or_permit(self):
        with patch.object(db, "_sync_operation_job") as sync:
            db.update_job(self.job, status="cancelled")
            before = self.snapshot()
            sync.reset_mock()
            result = fixture.admit(self.job)
            sync.assert_not_called()
        self.assertEqual(["not_claimable"], result["blocked_by"])
        self.assertEqual(before, self.snapshot())
        self.assertEqual([{}], job_source_writes.pending_payloads(self.job))
        self.assertFalse(any(permit_and_request_counts().values()))

    def test_closeout_commits_progress_and_result_before_one_notification(self):
        seen = []
        when = "2026-12-16T22:11:00+00:00"
        with patch.object(db, "_sync_operation_job", side_effect=lambda _: seen.append(db.get_job(self.job))), \
                patch.object(db, "_registration_now", return_value=when):
            with fixture.capture_writes() as observed:
                db.finish_job_progress(self.job, success=True, status="partial_success", error="")
        self.assertEqual(["锁读", "写", "待办", "读"], observed)
        self.assertEqual([db.get_job(self.job)], seen)
        row = seen[0]
        self.assertEqual(("partial_success", when, 73, "fixture@example.invalid", ""),
                         (row["status"], row["completed_at"], row["account_id"], row["email"], row["error_message"]))
        complete = row["progress_steps"]["complete"]
        self.assertEqual(("success", when), (complete["state"], complete["completed_at"]))
        pending, = job_source_writes.pending_payloads(self.job)
        self.assertEqual([complete["transition_id"]], [
            item["transition"]["transition_id"] for item in pending["transitions"] if item["stage"] == "complete"
        ])
        self.assertNotIn(row["email"], str(pending))

    def test_failure_pending_error_rolls_back_steps_and_terminal_fields(self):
        with patch.object(db, "_sync_operation_job") as sync:
            db.update_job_progress(self.job, "network", "running")
            sync.reset_mock()
            before = self.snapshot()
            with job_source_writes.fail_pending_insert(), self.assertRaisesRegex(RuntimeError, "注入投影待办写入中断"):
                db.finish_job_progress(self.job, success=False, detail="测试失败", status="failed", error="测试失败")
            sync.assert_not_called()
            self.assertEqual(before, self.snapshot())
            db.finish_job_progress(self.job, success=False, detail="测试失败", status="failed", error="测试失败",
                                   email="second@example.invalid", account_id=81)
            sync.assert_called_once_with(self.job)
        row = self.snapshot()
        self.assertEqual(("failed", "network", 81, "second@example.invalid", "测试失败"),
                         (row["status"], row["failure_stage"], row["account_id"], row["email"], row["error_message"]))
        self.assertEqual("failed", row["progress_steps"]["network"]["state"])
