"""旧注册来源只补自身历史，不改变当前任务或共享 Attempt。"""
from uuid import uuid4

from core.storage import registration
from core.storage.operations import store
from tests.storage_support import operations_account_facts, operations_projection_records as facts, record_fixtures
from tests.storage_support.operations_registration_facts import registration_chain_task_id, registration_run_id
from tests.storage_support.registration_progress_facts import progress_events
from tests.storage_support.registration_historical_sources import project_while_selecting_native
from tests.support_pg import PostgresTestCase


class HistoricalRegistrationSourceTests(PostgresTestCase):
    def setUp(self):
        operations_account_facts.initialize_records()
        registration.reset_ready()
        registration.init()
        store.reset_ready()
        store.init()
        self.old_account = record_fixtures.create_account({"email": "old@example.test"})
        self.new_account = record_fixtures.create_account({"email": "new@example.test"})

    def job(self, **changes):
        return record_fixtures.create_registration_job({
            "job_uuid": str(uuid4()), "status": "failed", "email": "old@example.test",
            "account_id": self.old_account, "job_type": "registration", "batch_id": str(uuid4()),
            "created_at": "2026-12-01T00:00:00Z", **changes,
        })

    def newer_job(self, root, **changes):
        return self.job(
            status="running", root_job_id=root, parent_job_id=root, retry_attempt=1,
            email="new@example.test", account_id=self.new_account, config_snapshot={"workers": 2}, **changes,
        )

    def test_old_callback_preserves_shared_attempt_and_current_task(self):
        for latest_status in ("running", "success"):
            with self.subTest(status=latest_status):
                old = self.job()
                store.sync_registration_job(old)
                newer = self.newer_job(old, progress_stage="email")
                record_fixtures.update_registration_job(newer, {"status": latest_status})
                store.sync_registration_job(newer)
                attempt = registration.get_attempt_by_job(newer)
                task_id = registration_chain_task_id(old)
                current = facts.projection_task(task_id)
                record_fixtures.update_registration_job(old, {"status": "running", "progress_stage": "network"})
                store.sync_registration_job(old)
                self.assertEqual(attempt, registration.get_attempt_by_job(newer))
                self.assertEqual(current, facts.projection_task(task_id))
                self.assertEqual("running", facts.projection_run(registration_run_id(old))["status"])

    def test_first_old_job_projection_keeps_native_current_run_and_attempt(self):
        old = self.job(progress_steps={"network": {
            "transition_id": "historical-transition", "state": "failed", "occurred_at": "2026-12-01T00:00:01Z",
        }})
        newer = self.newer_job(old)
        store.sync_registration_job(newer)
        task_id = registration_chain_task_id(old)
        native = facts.create_projection_run({
            "run_uuid": str(uuid4()), "task_id": task_id, "run_no": 10,
            "source_system": "operation_runtime", "source_id": str(uuid4()), "status": "running",
            "progress_stage": "token", "data": {"config_snapshot": {"workers": 8}},
        })
        facts.select_current_run(task_id, native, running=True)
        current = facts.projection_task(task_id)
        attempt = registration.get_attempt_by_job(newer)
        store.sync_registration_job(old)
        self.assertEqual(current, facts.projection_task(task_id))
        self.assertEqual(attempt, registration.get_attempt_by_job(newer))
        history = facts.projection_run(registration_run_id(old))
        self.assertEqual((str(old), "failed"), (history["source_id"], history["status"]))
        event, = progress_events(task_id)
        self.assertEqual(history["id"], event["run_id"])
        self.assertEqual("historical-transition", event["event_uuid"])

    def test_native_run_selected_during_source_check_retries_without_stale_writes(self):
        old = self.job()
        newer = self.newer_job(old)
        store.sync_registration_job(newer)
        task_id = registration_chain_task_id(old)
        native = facts.create_projection_run({
            "run_uuid": str(uuid4()), "task_id": task_id, "run_no": 10,
            "source_system": "registration_chains", "source_id": str(uuid4()), "status": "running",
        })
        attempt = registration.get_attempt_by_job(newer)
        current = project_while_selecting_native(old, task_id, native)
        self.assertEqual(current, facts.projection_task(task_id))
        self.assertEqual(attempt, registration.get_attempt_by_job(newer))

    def test_new_terminal_job_keeps_live_other_batch_but_ignores_phantom_activity(self):
        old = self.job(status="running")
        store.sync_registration_job(old)
        task_id = registration_chain_task_id(old)
        current = facts.projection_task(task_id)
        attempt = registration.get_attempt_by_job(old)
        newer = self.newer_job(old)
        record_fixtures.update_registration_job(newer, {"status": "stopped"})
        store.sync_registration_job(newer)
        self.assertEqual(current, facts.projection_task(task_id))
        self.assertEqual(attempt, registration.get_attempt_by_job(old))
        self.assertEqual("stopped", facts.projection_run(registration_run_id(newer))["status"])
        # 来源已经结束而投影仍显示 running 时，不能把它当作存活执行。
        record_fixtures.update_registration_job(old, {"status": "success"})
        store.sync_registration_job(newer)
        terminal = facts.projection_task(task_id)
        self.assertEqual("stopped", terminal["status"])
        self.assertEqual(registration_run_id(newer), terminal["last_run_id"])
        store.sync_registration_job(newer)
        self.assertEqual(terminal, facts.projection_task(task_id))
