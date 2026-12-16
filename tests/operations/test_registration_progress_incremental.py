"""注册进度增量投影与旧 Job 回调的覆盖保护。"""
from datetime import datetime, timezone
from uuid import UUID, uuid4

from core.storage import registration
from core.storage.operations import store
from tests.storage_support import operations_account_facts, operations_projection_records, record_fixtures
from tests.storage_support.operations_registration_facts import registration_chain_task_id
from tests.storage_support.registration_progress_facts import (
    count_progress_statements, progress_events, project_cancelled, project_ordered_progress, project_with_obsolete_pointer,
)
from tests.support_pg import PostgresTestCase

STAMP = "2026-10-15T12:00:00+00:00"


def transitions(count, *, offset=0):
    # UUID 逆序，时间相同，排序只能依赖来源顺序。
    return [
        dict(transition_id=str(UUID(int=offset + 10000 - index)), state="running", occurred_at=STAMP, detail=f"进度 {index}")
        for index in range(count)
    ]


def steps(history):
    return {"email_otp": {**history[-1], "transitions": history}}


class RegistrationProgressIncrementalTests(PostgresTestCase):
    def setUp(self):
        operations_account_facts.initialize_records()
        registration.reset_ready()
        registration.init()
        store.reset_ready()
        store.init()

    def create_job(self, **changes):
        job_id = record_fixtures.create_registration_job({
            "job_uuid": str(uuid4()), "status": "running", "progress_stage": "email_otp",
            "created_at": STAMP, "updated_at": STAMP, **changes,
        })
        return job_id

    def test_replay_and_append_leave_prior_rows_untouched(self):
        for count in (1, 23, 100):
            with self.subTest(count=count):
                history = transitions(count + 1, offset=count * 10000)
                job_id = self.create_job(progress_steps=steps(history[:-1]))
                store.sync_registration_job(job_id)
                task_id = registration_chain_task_id(job_id)
                original = progress_events(task_id)
                self.assertEqual([item["transition_id"] for item in history[:-1]],
                                 [row["event_uuid"] for row in original])
                self.assertEqual({datetime(2026, 10, 15, 12, tzinfo=timezone.utc)},
                                 {row["created_at"] for row in original})
                with count_progress_statements() as replay:
                    store.sync_registration_job(job_id)
                replayed = progress_events(task_id)
                record_fixtures.update_registration_job(job_id, {"progress_steps": steps(history)})
                with count_progress_statements() as append:
                    store.sync_registration_job(job_id)
                appended = progress_events(task_id)
                self.assertEqual(count + 1, len(appended))
                self.assertEqual(history[-1]["transition_id"], appended[-1]["event_uuid"])
                for phase, rows in (("重放", replayed), ("追加", appended[:-1])):
                    with self.subTest(phase=phase):
                        self.assertEqual(0, sum(row["xmin"] != old["xmin"] for row, old in zip(rows, original)))
                        self.assertEqual(original, rows)
                self.assertEqual(0, replay["writes"])
                self.assertEqual(1, append["writes"])
                self.assertLessEqual(max(append["reads"], replay["reads"]), 1)

    def test_interleaved_stages_replay_in_source_order(self):
        job_id = self.create_job()
        store.sync_registration_job(job_id)
        task_id = registration_chain_task_id(job_id)
        run_id = operations_projection_records.projection_task(task_id)["last_run_id"]
        history = list(zip(["email_otp", "token", "email_otp"], transitions(3)))
        with count_progress_statements() as result:
            project_ordered_progress(job_id, task_id, run_id, history, datetime.fromisoformat(STAMP))
        self.assertEqual(1, result["writes"])
        self.assertEqual([item["transition_id"] for _, item in history],
                         [row["event_uuid"] for row in progress_events(task_id)])

    def test_cancelled_projection_acknowledges_only_complete_task_updates_and_enqueue(self):
        for scenario in ("all", "missing", "enqueue_error"):
            with self.subTest(scenario=scenario):
                batch = str(uuid4())
                jobs = [self.create_job(status="pending", batch_id=batch) for _ in range(2)]
                store.sync_registration_job(jobs[0])
                if scenario != "missing":
                    store.sync_registration_job(jobs[1])
                result = project_cancelled(jobs, STAMP, fail_enqueue=scenario == "enqueue_error")
                task = operations_projection_records.projection_task(registration_chain_task_id(jobs[0]))
                self.assertEqual("cancelled", task["status"])
                self.assertEqual("cancelled", operations_projection_records.projection_run(task["last_run_id"])["status"])
                self.assertIs(scenario == "all", result)

    def test_obsolete_pointer_requests_retry_without_overwriting_current_task(self):
        job_id = self.create_job()
        store.sync_registration_job(job_id)
        task_id = registration_chain_task_id(job_id)
        original = operations_projection_records.projection_task(task_id)
        job = record_fixtures.snapshot_registration_job(job_id)
        with self.assertRaises(RuntimeError) as caught:
            project_with_obsolete_pointer({**job, "status": "failed"})
        self.assertEqual("ProjectionChanged", type(caught.exception).__name__)
        self.assertEqual(original, operations_projection_records.projection_task(task_id))

    def test_duplicate_across_chunks_keeps_last_known_time_and_source_order(self):
        history = transitions(1001)
        corrected = dict(history[0], occurred_at="2026-10-15T12:00:01+00:00")
        unknown = dict(history[0], detail="更正，无新时间", occurred_at=None)
        job_id = self.create_job(progress_steps=steps([*history, corrected, unknown]))
        with count_progress_statements() as first:
            store.sync_registration_job(job_id)
        task_id = registration_chain_task_id(job_id)
        rows = progress_events(task_id)
        self.assertEqual([item["transition_id"] for item in history], [row["event_uuid"] for row in rows])
        self.assertEqual("更正，无新时间", rows[0]["message"])
        self.assertEqual(datetime(2026, 10, 15, 12, 0, 1, tzinfo=timezone.utc), rows[0]["created_at"])
        self.assertGreater(first["writes"], 1)
        self.assertLessEqual(first["writes"], 5)
        with count_progress_statements() as replay:
            store.sync_registration_job(job_id)
        self.assertEqual(0, replay["writes"])
        self.assertEqual(rows, progress_events(task_id))

    def test_second_chunk_failure_rolls_back_run_task_and_first_chunk(self):
        job_id = self.create_job()
        store.sync_registration_job(job_id)
        task_id = registration_chain_task_id(job_id)
        before = operations_projection_records.projection_task(task_id)
        run = operations_projection_records.projection_run(before["last_run_id"])
        record_fixtures.update_registration_job(job_id, {
            "progress_stage": "complete", "progress_steps": steps(transitions(1001)),
        })
        with self.assertRaisesRegex(RuntimeError, "跨块进度事件写入失败"):
            with count_progress_statements(fail_at=2):
                store.sync_registration_job(job_id)
        self.assertEqual([], progress_events(task_id))
        self.assertEqual(run, operations_projection_records.projection_run(before["last_run_id"]))
        self.assertEqual(before, operations_projection_records.projection_task(task_id))

    def test_same_second_success_and_legacy_correction_keep_clock_per_source(self):
        first, second = transitions(2)
        second["state"] = "success"
        progress = {**steps([first, second]), "other": {"state": "running"}}
        job_id = self.create_job(progress_steps=progress)
        store.sync_registration_job(job_id)
        task_id = registration_chain_task_id(job_id)
        before = progress_events(task_id)
        events = [row for row in before if row["source_system"] == "registration_progress_events"]
        self.assertEqual(["stage.running", "stage.success"], [row["event_type"] for row in events])
        later = "2026-10-15T12:01:00+00:00"
        first["occurred_at"] = later
        progress["other"]["detail"] = "未知时间"
        record_fixtures.update_registration_job(job_id, {"progress_steps": progress, "updated_at": later})
        store.sync_registration_job(job_id)
        after = progress_events(task_id)
        self.assertEqual([row["id"] for row in before], [row["id"] for row in after])
        for original, row in zip(before, after):
            if row["event_uuid"] == first["transition_id"]:
                self.assertEqual(datetime.fromisoformat(later), row["created_at"])
            elif row["source_system"] == "registration_progress":
                self.assertEqual(original["created_at"], row["created_at"])
                self.assertEqual("未知时间", row["message"])
            else:
                self.assertEqual(original, row)

    def test_only_corrected_transition_changes_and_duplicate_key_uses_last_value(self):
        first, second = transitions(2)
        job_id = self.create_job(progress_steps=steps([first, second]))
        store.sync_registration_job(job_id)
        task_id = registration_chain_task_id(job_id)
        before = progress_events(task_id)
        corrected = dict(first, detail="修正进度", occurred_at="2026-10-15T12:00:01+00:00")
        record_fixtures.update_registration_job(job_id, {"progress_steps": steps([first, second, corrected])})
        store.sync_registration_job(job_id)
        after = progress_events(task_id)
        self.assertEqual(2, len(after))
        self.assertEqual(before[0]["id"], after[0]["id"])
        self.assertEqual(first["transition_id"], after[0]["event_uuid"])
        self.assertEqual("修正进度", after[0]["message"])
        self.assertEqual(datetime(2026, 10, 15, 12, 0, 1, tzinfo=timezone.utc), after[0]["created_at"])
        self.assertNotEqual(before[0]["xmin"], after[0]["xmin"])
        self.assertEqual(before[1], after[1])

    def test_legacy_stage_without_id_preserves_unknown_time_and_uuid(self):
        legacy = {"state": "running", "detail": "开始"}
        job_id = self.create_job(progress_steps={"email_otp": legacy})
        store.sync_registration_job(job_id)
        task_id = registration_chain_task_id(job_id)
        original, = progress_events(task_id)
        self.assertEqual("registration_progress", original["source_system"])
        self.assertEqual(f"{job_id}:stage:email_otp", original["source_id"])
        self.assertFalse(original["detail"]["event_time_known"])
        record_fixtures.update_registration_job(job_id, {"updated_at": "2026-10-16T12:00:00+00:00"})
        store.sync_registration_job(job_id)
        self.assertEqual([original], progress_events(task_id))
        legacy["detail"] = "继续"
        record_fixtures.update_registration_job(job_id, {"progress_steps": {"email_otp": legacy}})
        store.sync_registration_job(job_id)
        changed, = progress_events(task_id)
        self.assertEqual("继续", changed["message"])
        for key in ("id", "event_uuid", "created_at"):
            self.assertEqual(original[key], changed[key])

    def test_old_callback_updates_own_run_without_replacing_current_task(self):
        for latest_status in ("running", "success"):
            with self.subTest(latest_status=latest_status):
                old = self.create_job(status="failed", batch_id=str(uuid4()), email="old@example.test",
                                      route_attempt_no=1, config_snapshot={"workers": 1})
                store.sync_registration_job(old)
                task_id = registration_chain_task_id(old)
                old_run = operations_projection_records.projection_task(task_id)["last_run_id"]
                new = self.create_job(root_job_id=old, parent_job_id=old, retry_attempt=1, batch_id=str(uuid4()),
                                      email="new@example.test", progress_stage="complete", status=latest_status,
                                      route_attempt_no=2, config_snapshot={"workers": 2})
                store.sync_registration_job(new)
                current = operations_projection_records.projection_task(task_id)
                self.assertEqual(new, current["data"]["latest_legacy_job_id"])
                self.assertNotEqual(old_run, current["last_run_id"])
                record_fixtures.update_registration_job(old, {"status": "running", "progress_stage": "password"})
                store.sync_registration_job(old)
                self.assertEqual("running", operations_projection_records.projection_run(old_run)["status"])
                self.assertEqual(current, operations_projection_records.projection_task(task_id))

    def test_late_first_projection_of_root_keeps_current_retry_and_run_order(self):
        old = self.create_job(status="failed", email="old@example.test", progress_steps=steps(transitions(1)))
        new = self.create_job(root_job_id=old, parent_job_id=old, retry_attempt=1,
                              status="success", email="new@example.test")
        store.sync_registration_job(new)
        task_id = registration_chain_task_id(old)
        current = operations_projection_records.projection_task(task_id)
        store.sync_registration_job(old)
        self.assertEqual(current, operations_projection_records.projection_task(task_id))
        event, = progress_events(task_id)
        historical = operations_projection_records.projection_run(event["run_id"])
        self.assertEqual(str(old), historical["source_id"])
        self.assertEqual(1, historical["run_no"])
        store.sync_registration_job(new)
        self.assertEqual(current, operations_projection_records.projection_task(task_id))
