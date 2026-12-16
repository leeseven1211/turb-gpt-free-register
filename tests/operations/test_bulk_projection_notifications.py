"""受管任务的事件留痕与批量目标版本分别按实际变化写入。"""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from core import account_task_store
from core.bulk_operations import adapters
from core.operations import concurrency, run_log
from core.storage.operations import bulk, store
from tests.bulk.bulk_adapter_managed_cases import ManagedAdapterTestsPart1
from tests.bulk.bulk_adapter_submission_cases import BulkAdapterStoreTestsPart1
from tests.storage_support import bulk_control_snapshots as facts
from tests.storage_support import bulk_lifecycle_facts as lifecycle
from tests.storage_support import bulk_notification_scenario as scenario
from tests.storage_support.bulk_record_facts import seed_accounts
from tests.storage_support.operations_cancellation_work import cancellation_scope
from tests.support_pg import PostgresTestCase


class ManagedNotificationTests(PostgresTestCase):
    batch = ManagedAdapterTestsPart1.batch
    context = BulkAdapterStoreTestsPart1.context

    def setUp(self):
        self.enterContext(patch.dict(os.environ, {
            "OPERATION_TASK_DB_SCHEMA": self.schema, "ACCOUNT_TASK_DB_SCHEMA": self.schema,
        }))
        self.enterContext(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(account_task_store, "_READY_KEY", ""))
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(run_log, "_LOG_ROOT", root))
        self.enterContext(patch.object(run_log, "_TASK_LOG_ROOT", root / "tasks"))
        self.enterContext(patch("core.operations.task_gateway.notify_dispatch"))
        self.enterContext(patch("core.runtime.capabilities.account_setup_unavailable", return_value=None))
        self.enterContext(patch("core.accounts.operation_settings.completion_deployment_unavailable", return_value=None))
        self.enterContext(patch("core.bulk_operations.catalog.capture_settings",
                                return_value={"config_revision": "12", "effective_settings": {}}))
        lifecycle.reset_operation_readiness()
        lifecycle.initialize_operation_store()
        seed_accounts([{"id": i, "email": f"bulk-{i}@example.test", "status": "success",
                        "access_token": "isolated-test-value"} for i in (1, 2)])
        account_task_store.init()
        lifecycle.reset_bulk_readiness()
        lifecycle.initialize_bulk_store()

    def submit(self, key="account_completion", *, count=1):
        self.batch_id = self.batch(key, count=count)["id"]
        self.assertEqual(bulk.process_batch(self.batch_id, adapters.submit_chunk)["submitted"], count)
        self.runs = facts.runs_batch_id(self.batch_id)
        self.run_id = self.runs[0]["id"]
        self.task_id = self.runs[0]["task_id"]
        self.target_id = self.runs[0]["data"]["bulk_target_round_id"]
        bulk.project_pending()

    def claim(self):
        claimed = store.claim_run(self.run_id, execution_id="isolated-worker", worker_pid=1)
        self.assertEqual(claimed["status"], "running")
        bulk.project_pending()
        return claimed

    def target(self):
        return facts.batch_target_rounds_id(self.target_id)[0]

    def revisions(self):
        seen = [row["source_revision"] for row in facts.projection_outbox_all()
                if row["target_round_id"] == self.target_id and row["consumer_kind"] == "bulk_target"]
        return self.target()["source_revision"], seen

    def assert_notifications(self, before, count):
        revision, seen = before
        self.assertEqual(self.revisions(), (revision + count, seen + list(range(revision + 1, revision + count + 1))))

    def test_notes_keep_all_events_logs_and_heartbeat_without_advancing_projection(self):
        self.submit()
        self.claim()
        before, target = self.revisions(), self.target()
        run = facts.runs_all()[0]
        messages = [f"合成说明 {n}" for n in range(23)]
        for message in messages:
            store.append_runtime_event(self.run_id, stage="network", message=message)
        after = facts.runs_all()[0]
        self.assertGreater(after["heartbeat_at"], run["heartbeat_at"])
        self.assertEqual(after["progress_stage"], run["progress_stage"])
        self.assertEqual(after["progress_steps"], run["progress_steps"])
        events = store.list_task_events(self.task_id, run_id=self.run_id)["items"]
        notes = [item for item in events if item["event_type"] == "note.info"]
        self.assertEqual([row["message"] for row in notes], messages)
        logs = store.read_task_run_log(self.task_id, self.run_id, q="合成说明")["items"]
        self.assertEqual([row["event_uuid"] for row in logs], [row["event_uuid"] for row in notes])
        self.assert_notifications(before, 0)
        self.assertEqual(bulk.project_pending(), 0)
        self.assertEqual(self.target(), target)

    def test_twofa_stage_changes_project_but_unchanged_stage_still_saves_steps(self):
        self.submit("twofa_setup")
        self.claim()
        for stage in ("network", "set_twofa"):
            before = self.revisions()
            store.append_runtime_event(self.run_id, stage=stage, event_type="stage.running", message="切换阶段")
            self.assert_notifications(before, 1)
            self.assertEqual(bulk.project_pending(), 1)
            self.assertEqual(self.target()["result"]["result"]["failure_stage"], stage)
            before = self.revisions()
            store.append_runtime_event(self.run_id, stage=stage, state="running", message="继续执行")
            store.append_runtime_event(self.run_id, stage=stage + "_result", state="success", message="完成步骤")
            store.append_runtime_event(self.run_id, stage="complete", message="步骤说明")
            self.assertEqual(facts.runs_all()[0]["progress_steps"][stage], "success")
            self.assert_notifications(before, 0)
            self.assertEqual(self.target()["result"]["result"]["failure_stage"], stage)

    def test_cancel_skips_do_not_project_and_terminal_cancel_projects_once(self):
        self.submit()
        before = self.revisions()
        self.assertTrue(store.request_run_cancel(self.run_id, expected_status="running")["cancel_skipped"])
        self.assert_notifications(before, 0)
        self.assertEqual(store.request_run_cancel(self.run_id, expected_status="queued")["status"], "cancelled")
        self.assert_notifications(before, 1)
        self.assertEqual(store.request_run_cancel(self.run_id)["status"], "cancelled")
        self.assert_notifications(before, 1)
        self.assertEqual(len(facts.events_cancel_requested()), 1)
        self.assertEqual(bulk.project_pending(), 1)
        self.assertEqual(bulk.get_batch(self.batch_id)["counts"]["cancelled"], 1)

    def test_repeated_cancel_keeps_audit_but_only_changed_reason_projects_again(self):
        self.submit()
        self.claim()
        before = self.revisions()
        for reason, count in (("停止", 1), ("停止", 1), ("重新说明", 2)):
            self.assertEqual(store.request_run_cancel(self.run_id, reason=reason)["status"], "cancelling")
            self.assert_notifications(before, count)
        self.assertEqual([row["message"] for row in facts.events_cancel_requested()], ["停止", "停止", "重新说明"])

    def test_settling_only_projects_matching_transition(self):
        self.submit()
        before = self.revisions()
        self.assertFalse(store.mark_run_settling(self.run_id))
        self.assert_notifications(before, 0)
        self.claim()
        before = self.revisions()
        self.assertTrue(store.mark_run_settling(self.run_id))
        self.assertEqual(store.get_run(self.run_id)["status"], "settling")
        self.assert_notifications(before, 1)
        self.assertFalse(store.mark_run_settling(self.run_id))
        self.assert_notifications(before, 1)

    def test_claim_reentry_keeps_owner_and_projection_revision(self):
        self.submit()
        self.claim()
        before = self.revisions()
        self.assertIsNone(store.claim_run(self.run_id, execution_id="late-worker", worker_pid=2))
        self.assertEqual(store.get_run(self.run_id)["execution_id"], "isolated-worker")
        self.assert_notifications(before, 0)

    def test_requeue_only_projects_a_successful_transition(self):
        self.submit()
        self.claim()
        before = self.revisions()
        options = dict(execution_id="isolated-worker", reason="等待资源", delay_seconds=0)
        result = store.requeue_claimed_run(self.run_id, **options)
        self.assertEqual(result["status"], "queued")
        self.assert_notifications(before, 1)
        self.assertIsNone(store.requeue_claimed_run(self.run_id, **options))
        self.assert_notifications(before, 1)

    def test_finish_reentry_keeps_first_terminal_result_and_version(self):
        self.submit()
        self.claim()
        before = self.revisions()
        store.finish_run(self.run_id, status="failed", error="合成失败")
        self.assert_notifications(before, 1)
        replay = store.finish_run(self.run_id, status="success")
        self.assertEqual(replay["status"], "failed")
        self.assert_notifications(before, 1)
        self.assertEqual(bulk.project_pending(), 1)
        self.assertEqual(bulk.get_batch(self.batch_id)["counts"]["failed"], 1)

    def test_collection_cancel_projects_only_targets_with_new_cancel_facts(self):
        self.submit(count=2)
        self.claim()
        before = self.revisions()
        second = self.runs[1]["id"]
        requests = [{"id": run_id, "expected_status": "queued", "reason": "合成停止"}
                    for run_id in (self.run_id, second)]
        with cancellation_scope() as work:
            replies = work.cancel(requests)
        self.assertTrue(replies[self.run_id]["cancel_skipped"])
        self.assertEqual(replies[second]["status"], "cancelled")
        self.assert_notifications(before, 0)
        self.assertEqual(bulk.project_pending(), 1)
        self.assertEqual(bulk.get_batch(self.batch_id)["counts"]["cancelled"], 1)
        for status, reason, count in (("running", "停止", 1), ("cancelling", "停止", 1), ("cancelling", "变更", 2)):
            with cancellation_scope() as work:
                replies = work.cancel([{"id": self.run_id, "expected_status": status, "reason": reason}])
            self.assertEqual(replies[self.run_id]["status"], "cancelling")
            self.assert_notifications(before, count)
        self.assertEqual(len(facts.events_cancel_requested()), 4)

    def child(self, parent):
        with patch.object(concurrency, "current_execution", return_value=SimpleNamespace(claimed_run=parent)):
            return store.create_runtime_task(task_type="password_setup", account_id=parent["account_id"],
                email="bulk-child@example.test", source_system="webui_runtime", source_id="isolated-child")

    def test_new_child_notifies_once_and_idempotent_reentry_is_silent(self):
        self.submit()
        parent = self.claim()
        before = self.revisions()
        child = self.child(parent)
        self.assert_notifications(before, 1)
        self.assertEqual(self.child(parent)["run"]["id"], child["run"]["id"])
        link = scenario.replay_child(parent, child["run"]["id"])
        self.assertEqual(link["relation"], "owned_child")
        self.assertEqual(link["target_round_id"], self.target_id)
        self.assert_notifications(before, 1)
        self.assertEqual(len(facts.runs_all()), 2)

    def test_dependency_continuation_notifies_once_and_stale_retry_is_silent(self):
        self.submit()
        parent = self.claim()
        child = self.child(parent)
        store.finish_run(self.run_id, status="partial_success", result_summary={"awaiting_steps": ["account_setup"]})
        store.finish_run(child["run"]["id"], status="success")
        bulk.project_pending()
        before = self.revisions()
        options = dict(trigger="dependency_resume", expected_previous_run_id=self.run_id,
                       data={"retry_action": "dependency_resume"})
        resumed = store.retry_runtime_task(self.task_id, **options)
        self.assertNotEqual(resumed["id"], self.run_id)
        self.assertEqual(resumed["data"]["bulk_target_round_id"], self.target_id)
        self.assert_notifications(before, 1)
        self.assertTrue(store.retry_runtime_task(self.task_id, **options)["dependency_stale"])
        self.assert_notifications(before, 1)
        self.assertEqual(bulk.project_pending(), 1)
        self.assertEqual(self.target()["applied_revision"], before[0] + 1)
        self.assertEqual(bulk.get_batch(self.batch_id)["counts"]["queued"], 1)

    def test_inheritance_rolls_back_notification_with_child(self):
        self.submit()
        parent = self.claim()
        before, target = self.revisions(), self.target()
        with self.assertRaisesRegex(RuntimeError, "回滚"), scenario.abort_after_inheritance():
            self.child(parent)
        self.assert_notifications(before, 0)
        self.assertEqual(self.target(), target)
        self.assertEqual(len(facts.runs_all()), 1)
        self.assertEqual(len(facts.tasks_all()), 1)

    def test_note_waits_for_its_target_but_other_target_can_progress(self):
        self.submit(count=2)
        before = facts.projection_outbox_all()
        with ThreadPoolExecutor(1) as pool:
            with scenario.hold_target(self.batch_id, self.target_id) as blocked:
                peer = pool.submit(store.append_runtime_event, self.runs[1]["id"], stage="network", message="其他目标")
                self.assertTrue(peer.result(timeout=5)["id"])
                same = pool.submit(store.append_runtime_event, self.run_id, stage="network", message="当前目标")
                self.assertTrue(blocked())
                self.assertFalse(same.done())
            self.assertTrue(same.result(timeout=5)["id"])
        self.assertEqual(facts.projection_outbox_all(), before)
