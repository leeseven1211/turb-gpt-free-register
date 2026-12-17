"""派发轮询只取容量预筛字段，保持旧配置、排序、回退和重试结果。"""
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, patch

from core.registration import admission, auto_retry, job_scheduler, local_executor, service
from core.storage.registration import dispatch_reads
from tests.storage_support.dispatch_candidate_reads import seed_candidate
from tests.storage_support.orm_rows import mapped_operations, query_count
from tests.support_pg import PostgresTestCase
from tests.support_runtime import standalone_owner_fixture


class DispatchCandidateReadTests(PostgresTestCase):
    def test_empty_scheduler_poll_skips_cursor_and_capacity_read(self):
        seed_candidate("uncommitted", {"registration_dispatch_ready": False})
        dispatch_reads.pending_jobs(for_dispatch=True)
        pool = Mock()
        pool.available_slots.return_value = 1
        with (standalone_owner_fixture(), patch.object(local_executor, "get_executor", return_value=pool),
              patch.object(admission, "dispatch_candidates", side_effect=AssertionError("空队列读取容量")),
              query_count() as queries):
            self.assertEqual(0, job_scheduler.dispatch_pending_once())
        self.assertEqual(1, queries.count)
        pool.try_submit.assert_not_called()

    def test_large_progress_and_configuration_stay_out_of_dispatch_results(self):
        wide = {"progress_steps": {"detail": "p" * 16384}, "config_snapshot": {
            "registration_driver": "protocol", "extra": "s" * 16384,
        }}
        first = seed_candidate("a", {**wide, "batch_workers": "17"}, account_id=13, root_job_id=11)
        second = seed_candidate("b", {**wide, "batch_workers": 2}, attempt_id=7)
        with mapped_operations() as observed, query_count() as queries:
            narrow = dispatch_reads.pending_jobs(for_dispatch=True)
        self.assertEqual(1, queries.count)
        self.assertEqual(["registration_jobs"], observed["select"])
        self.assertEqual([first, second], [row["id"] for row in narrow])
        self.assertEqual(["17", 2], [row["batch_workers"] for row in narrow])
        self.assertEqual((13, 11, 7), (narrow[0]["account_id"], narrow[0]["root_job_id"], narrow[1]["attempt_id"]))
        for row in narrow:
            self.assertNotIn("progress_steps", row)
            self.assertEqual({"registration_driver": "protocol"}, row["config_snapshot"])
        self.assertEqual(wide["progress_steps"], dispatch_reads.pending_jobs()[0]["progress_steps"])

    def test_dispatch_visibility_driver_precedence_and_fair_order_match_full_rows(self):
        legacy = {"data": {"registration_dispatch_ready": True, "config_snapshot": {"registration_driver": "api"}}}
        shown = [
            seed_candidate("legacy", legacy),
            seed_candidate("empty", {**legacy, "config_snapshot": {}}),
            seed_candidate("fallback", {**legacy, "config_snapshot": None}),
            seed_candidate("override", {"registration_dispatch_ready": True,
                                        "data": {"registration_dispatch_ready": False}}),
            seed_candidate("encoded", {**legacy, "batch_workers": 7}, encoded=True),
            seed_candidate("retry", {}, job_type="twofa_retry"),
        ]
        seed_candidate("hidden", {"data": {"registration_dispatch_ready": False}})
        seed_candidate("override-hidden", {**legacy, "registration_dispatch_ready": "false"})
        seed_candidate("null-hidden", {"registration_dispatch_ready": None, "data": {"registration_dispatch_ready": False}})
        seed_candidate("running", legacy, status="running")
        with patch.object(service, "configured_registration_driver", return_value="roxy"):
            full = admission.pending_jobs()
            narrow = admission.pending_jobs(for_dispatch=True)
        self.assertEqual(sorted(shown), sorted(row["id"] for row in narrow))
        keys = ("id", "task_type", "batch_key", "dispatch_position", "batch_workers")
        self.assertEqual([[row.get(key) for key in keys] for row in full],
                         [[row.get(key) for key in keys] for row in narrow])
        by_id = {row["id"]: row["task_type"] for row in narrow}
        self.assertEqual(["registration_proto2", "registration_roxy", "registration_proto2",
                          "registration_roxy", "registration_proto2", "account_setup_retry"],
                         [by_id[job_id] for job_id in shown])

    def test_selected_retry_keeps_worker_fallback_fields(self):
        job_id = seed_candidate("retry", {"log_file": "fallback.log", "registration_account_task_id": 9},
                                account_id=12, job_type="codex_retry")
        job, = dispatch_reads.pending_jobs(for_dispatch=True)
        with (patch.object(admission, "run_job", side_effect=lambda identity, run: run()),
              patch.object(service.db, "get_job", return_value=None),
              patch.object(service, "_run_codex_retry_job") as run):
            service._execute_queued_job(job)
        run.assert_called_once_with(job_id, "fallback.log", "retry@invalid.example", 12, 9)

    def test_retry_scan_keeps_eligibility_order_and_count_without_progress(self):
        now = datetime(2026, 12, 2, tzinfo=timezone.utc)
        detail = {"completed_at": (now - timedelta(hours=1)).isoformat(), "auto_retry_count": 1,
                  "progress_steps": {"old": "x" * 4096}}
        first = seed_candidate("first", detail, status="failed")
        second = seed_candidate("second", detail, status="failed", encoded=True)
        seed_candidate("disabled", {**detail, "auto_retry_disabled": True}, status="failed")
        seed_candidate("early", {**detail, "completed_at": now.isoformat()}, status="failed")
        seed_candidate("old", {**detail, "completed_at": (now - timedelta(days=2)).isoformat()}, status="failed")
        seed_candidate("exhausted", {**detail, "retry_attempt": 3}, status="failed")
        parent = seed_candidate("parent", detail, status="failed")
        seed_candidate("child", {}, parent_job_id=parent)
        with query_count() as queries:
            chosen = auto_retry._candidates(now, 180, 2)
        self.assertEqual(1, queries.count)
        self.assertEqual([second, first], [row["id"] for row in chosen])
        self.assertEqual([1, 1], [auto_retry._job_data(row)["auto_retry_count"] for row in chosen])
        self.assertNotIn("progress_steps", chosen[1]["data"])
        self.assertIn("progress_steps", dispatch_reads.auto_retry_candidates(2, scan_limit=1)[0]["data"])
