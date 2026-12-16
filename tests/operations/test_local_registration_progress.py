"""已绑定注册 Run 的局部同步条件和未确认进度的事件顺序。"""
from uuid import uuid4

from core.storage import registration
from core.storage.operations import store
from tests.storage_support import local_registration_progress as local
from tests.storage_support import operations_account_facts, operations_projection_records, record_fixtures
from tests.storage_support.operations_registration_facts import registration_chain_task_id
from tests.storage_support.registration_progress_facts import count_progress_statements, progress_events
from tests.support_pg import PostgresTestCase


STAMP = "2026-12-01T01:02:03+00:00"


def transition(stage, state="running"):
    return {"stage": stage, "transition": {
        "transition_id": uuid4().hex, "route_attempt_no": 1, "occurred_at": STAMP, "state": state,
        "detail": f"记录 {stage} {state}",
    }}


class LocalRegistrationProgressTests(PostgresTestCase):
    def setUp(self):
        operations_account_facts.initialize_records()
        registration.reset_ready()
        registration.init()
        store.reset_ready()
        store.init()
        self.job_id = record_fixtures.create_registration_job({
            "job_uuid": str(uuid4()), "status": "running", "progress_stage": "network",
            "batch_id": str(uuid4()), "email": "local-project@example.test",
            "created_at": STAMP, "updated_at": STAMP,
            "config_snapshot": {"workers": 10, "password_enabled": True},
        })
        store.sync_registration_job(self.job_id)
        self.task_id = registration_chain_task_id(self.job_id)
        self.task = operations_projection_records.projection_task(self.task_id)
        self.run_id = self.task["last_run_id"]
        self.run = operations_projection_records.projection_run(self.run_id)
        self.job = record_fixtures.snapshot_registration_job(self.job_id, include_version=True)
        self.metadata = [{"payload": {"metadata": True}}]

    def test_interleaved_pending_and_late_activities_preserve_event_order_and_card(self):
        start, other, success, audit = changes = [
            transition("email"), transition("page"), transition("email", "success"), transition("email"),
        ]
        card = {**success["transition"], "transitions": [
            item["transition"] for item in (start, success, audit)
        ]}
        job = {**self.job, "progress_stage": "email", "progress_steps": {"email": card, "page": other["transition"]}}
        pending = [{"payload": item} for item in changes]
        with count_progress_statements() as counts:
            self.assertTrue(local.project_changes(job, pending))
        self.assertEqual(1, counts["writes"])
        self.assertEqual(1, counts["reads"])
        self.assertEqual([item["transition"]["transition_id"] for item in changes],
                         [row["event_uuid"] for row in progress_events(self.task_id)])
        task = operations_projection_records.projection_task(self.task_id)
        run = operations_projection_records.projection_run(self.run_id)
        self.assertEqual("email", task["current_stage"])
        self.assertEqual("email", run["progress_stage"])
        self.assertEqual("success", run["progress_steps"]["email"]["state"])
        self.assertEqual(self.task["batch_id"], task["batch_id"])
        with count_progress_statements() as replay:
            self.assertTrue(local.project_changes(job, pending))
        self.assertEqual(0, replay["writes"])

    def test_rolled_routes_and_multi_step_completion_replay_once_in_source_order(self):
        changes = [transition("email"), transition("token"), transition("email", "success"), transition("complete")]
        pending = [{"payload": changes[0]}, {"payload": {"transitions": changes[1:]}}]
        self.assertFalse(local.project_changes(self.job, pending))
        with count_progress_statements() as counts:
            local.project_backlog(self.job_id, self.task_id, self.run_id, pending)
        self.assertEqual(1, counts["writes"])
        self.assertEqual([item["transition"]["transition_id"] for item in changes],
                         [row["event_uuid"] for row in progress_events(self.task_id)])
        self.assertEqual(self.task, operations_projection_records.projection_task(self.task_id))
        self.assertEqual(self.run, operations_projection_records.projection_run(self.run_id))

    def test_changed_owner_or_pending_semantics_requires_full_projection(self):
        self.assertTrue(local.project_changes(self.job, self.metadata))
        for update in (
            {"status": "success"}, {"job_uuid": str(uuid4())}, {"batch_id": str(uuid4())},
            {"email": "new@example.test"}, {"route_attempt_no": 2}, {"attempt_id": self.job["attempt_id"] + 1},
            {"config_snapshot": {"workers": 2}}, {"account_id": 5}, {"root_job_id": self.job_id + 1},
        ):
            with self.subTest(changed=list(update)):
                self.assertFalse(local.project_changes({**self.job, **update}, self.metadata))
        for pending in ([], [{"payload": {}}], [{"payload": {"full": True}}]):
            self.assertFalse(local.project_changes(self.job, pending))
        local.mark_completion_handoff(self.run_id)
        self.assertFalse(local.project_changes(self.job, self.metadata))
        self.assertEqual([], progress_events(self.task_id))

    def test_first_account_match_requires_binding_before_skipping_same_email(self):
        self.assertTrue(local.project_changes(self.job, self.metadata))
        account_id = record_fixtures.create_account({
            "email": self.job["email"].upper(), "created_at": STAMP, "updated_at": STAMP,
        })
        self.assertFalse(local.project_changes(self.job, self.metadata))
        store.sync_registration_job(self.job_id)
        self.assertTrue(local.project_changes(self.job, self.metadata))
        record_fixtures.update_account(account_id, {"extra_json": {"registration_checkpoint": "registered"}})
        self.assertFalse(local.project_changes(self.job, self.metadata))
        store.sync_registration_job(self.job_id)
        self.assertTrue(local.project_changes(self.job, self.metadata))

    def test_registration_execution_identity_cannot_cross_generations(self):
        execution = uuid4().hex
        operations_projection_records.create_source_run({
            "run_uuid": uuid4().hex, "attempt_id": self.job["attempt_id"], "job_id": self.job_id,
            "run_no": 1, "status": "running", "execution_id": execution,
        })
        job = {**self.job, "execution_id": execution}
        self.assertTrue(local.project_changes(job, self.metadata))
        self.assertFalse(local.project_changes({**job, "execution_id": uuid4().hex}, self.metadata))

    def test_progress_after_route_error_matches_full_projection_diagnostics(self):
        record_fixtures.update_registration_job(self.job_id, {"error_message": "线路恢复：代理连接超时"})
        store.sync_registration_job(self.job_id)
        step = transition("email")
        record_fixtures.update_registration_job(self.job_id, {
            "progress_stage": "email", "progress_steps": {"email": step["transition"]},
        })
        job = record_fixtures.snapshot_registration_job(self.job_id, include_version=True)
        self.assertTrue(local.project_changes(job, [{"payload": step}]))
        current = operations_projection_records.projection_task(self.task_id)
        run = operations_projection_records.projection_run(self.run_id)
        store.sync_registration_job(self.job_id)
        self.assertEqual(current, operations_projection_records.projection_task(self.task_id))
        self.assertEqual(run, operations_projection_records.projection_run(self.run_id))

    def test_neither_target_row_waits_for_conflicting_locks(self):
        for hold_task in (True, False):
            with self.subTest(hold_task=hold_task), local.contested_projection(self.task, hold_task=hold_task):
                self.assertFalse(local.project_changes(self.job, self.metadata))
        self.assertTrue(local.project_changes(self.job, self.metadata))
        self.assertEqual(self.task, operations_projection_records.projection_task(self.task_id))
        self.assertEqual(self.run, operations_projection_records.projection_run(self.run_id))
