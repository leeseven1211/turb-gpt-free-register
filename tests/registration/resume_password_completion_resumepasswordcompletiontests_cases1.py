"""按场景拆分的回归用例；由原测试类组合并收集。"""
from tests.storage_support.internal_projection_commands import drain_projection_queue

from types import SimpleNamespace
from unittest.mock import patch
from core import account_task_store, db
from core.accounts import operation_handlers
from core.operations import task_gateway
from core.registration import service, standalone
from core.storage import registration
from core.storage.operations import store
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture
from tests.storage_support import team_registration_records
from tests.storage_support import resume_password_completion_dbfacts1


class ResumePasswordCompletionTestsCases1:
    def test_each_registration_driver_queues_the_same_shared_password_task(self):
        for driver in ("protocol_oss_2", "roxy"):
            with self.subTest(driver=driver):
                self.invoke(driver=driver)
                tasks = self.tasks()
                self.assertEqual(1, len(tasks))
                child = store.get_task(tasks[0]["id"], include_events=False)
                self.assertEqual(self.parent_id, child["parent_task_id"])
                self.assertEqual(["password"], child["runs"][-1]["data"]["steps"])
                self.assertEqual("protocol", child["runs"][-1]["data"]["config_snapshot"]["password_driver"])

    def test_same_resume_never_automatically_retries_a_terminal_password_task(self):
        self.invoke()
        self.assertEqual(1, len(self.tasks()))
        child = self.tasks()[0]
        store.finish_run(child["last_run_id"], status="failed", error="password_setup_network_failed")
        self.invoke()
        self.assertEqual(1, len(self.tasks()))
        self.assertEqual(1, len(store.get_task(child["id"], include_events=False)["runs"]))

    def test_no_automatic_password_task_without_required_confirmed_core(self):
        for result, enabled in (
            ({**self.result, "core_persisted": False, "registration_success": False}, True),
            ({**self.result, "registration_pending": True}, True),
            (self.result, False),
        ):
            with self.subTest(result=result, enabled=enabled):
                self.invoke(result=result, enabled=enabled)
                self.assertEqual([], self.tasks())
        team_registration_records.update_account(self.account_id, changes={"access_token": ""})
        self.invoke()
        self.assertEqual([], self.tasks())

    def test_confirmed_password_and_new_registration_do_not_trigger_completion(self):
        self.confirm_password()
        self.invoke()
        self.assertEqual([], self.tasks())
        team_registration_records.update_account(
            self.account_id,
            changes={
                "extra_json": {"account_password": "fixture-candidate", "account_password_state": "candidate"},
            },
        )
        registration.finish_run(self.run["id"], status="failed")
        self.run = registration.start_run(
            self.job["attempt_id"],
            action_type="registration",
            execution_id="fixture-resume",
            initial_status="running",
        )
        self.invoke()
        self.assertEqual([], self.tasks())

    def test_parent_waits_for_password_and_success_survives_projection_rebuild(self):
        self.invoke()
        self.assertEqual(1, len(self.tasks()))
        child = self.tasks()[0]
        self.finish_auth()
        self.assertEqual("waiting", self.parent()["status"])
        self.confirm_password()
        store.finish_run(child["last_run_id"], status="success")
        store.reset_ready()
        store.sync_registration_job(self.job["id"])
        parent = self.parent()
        self.assertEqual("success", parent["status"])
        self.assertFalse(parent["error_code"])
        self.assertFalse(parent["error_message"])
        self.assertEqual(self.parent_run_id, parent["last_run_id"])
        listed = next(
            item for item in store.list_tasks(status="success", page_size=100)["items"] if item["id"] == self.parent_id
        )
        self.assertFalse(listed["error_code"])
        self.assertFalse(listed["error_message"])

    def test_automatic_task_executes_with_real_operation_fence_and_password_receipt(self):
        from webui import runtime

        self.register_runtime_handlers()
        self.invoke()
        self.finish_auth()
        child = self.tasks()[0]

        def worker(email, **kwargs):
            self.assertEqual(self.email, email)
            self.assertEqual({"password"}, kwargs["steps"])
            self.assertEqual("protocol", kwargs["execution_settings"]["password_driver"])
            fence = kwargs["execution_fence"]
            self.assertEqual(child["last_run_id"], fence["run_id"])
            self.assertTrue(fence["execution_id"])
            self.assertTrue(fence["lease_token"])
            self.confirm_password()
            receipt = {
                "ok": True,
                "status": "success",
                "remote_receipt_state": "confirmed",
                "mutation_submitted": True,
                "password_added": True,
            }
            return {
                "ok": True,
                "status": "success",
                "password_driver": "protocol",
                "password_setup": receipt,
                "step_results": {"password": receipt},
            }

        with patch.object(runtime.codex_retry_service, "run_twofa_worker", side_effect=worker):
            result = task_gateway._execute_operation_handler("password_setup", child["last_run_id"])
        self.assertEqual("success", result["status"], result)
        self.assertEqual("success", self.parent()["status"])
        self.assertEqual("success", db.get_job(self.job["id"])["status"])

    def test_queued_automatic_task_skips_remote_submission_if_password_was_confirmed(self):
        from webui import runtime

        self.register_runtime_handlers()
        self.invoke()
        self.finish_auth()
        child = self.tasks()[0]
        self.confirm_password()
        with patch.object(
            runtime.codex_retry_service,
            "run_twofa_worker",
            side_effect=AssertionError("密码已确认后不应再次提交远端请求"),
        ):
            result = task_gateway._execute_operation_handler("password_setup", child["last_run_id"])
        self.assertEqual("success", result["status"], result)
        self.assertEqual("success", self.parent()["status"])

    def test_stopped_resume_cancels_queued_automatic_password_without_remote_submission(self):
        from webui import runtime

        self.register_runtime_handlers()
        self.invoke()
        self.finish_auth()
        child = self.tasks()[0]
        db.update_job(self.job["id"], status="stopped")
        with patch.object(
            runtime.codex_retry_service,
            "run_twofa_worker",
            side_effect=AssertionError("原注册已停止，不应再提交自动补密码"),
        ):
            result = task_gateway._execute_operation_handler("password_setup", child["last_run_id"])
        self.assertEqual("cancelled", result["status"], result)
        self.assertEqual("stopped", self.parent()["status"])

    def test_child_manual_retry_restores_parent_waiting_and_can_finish_successfully(self):
        self.invoke()
        self.finish_auth()
        child = self.tasks()[0]
        store.finish_run(child["last_run_id"], status="failed", error="password_setup_network_failed")
        retried = store.retry_runtime_task(child["id"])
        self.assertEqual("waiting", self.parent()["status"])
        self.confirm_password()
        store.finish_run(retried["id"], status="success")
        self.assertEqual("success", self.parent()["status"])

    def test_task_success_without_confirmed_password_does_not_mark_parent_success(self):
        self.invoke()
        self.finish_auth()
        store.finish_run(self.tasks()[0]["last_run_id"], status="success")
        self.assertEqual("partial_success", self.parent()["status"])
        self.assertEqual("registration_completion_incomplete", self.parent()["error_code"])

    def test_completion_uses_original_job_requirements_instead_of_current_global_settings(self):
        team_registration_records.update_registration_job(
            self.job["id"],
            changes={
                "config_snapshot": {
                    "password_enabled": True,
                    "plan_check_enabled": False,
                    "twofa_enabled": True,
                    "codex_enabled": False,
                }
            },
        )
        self.invoke()
        self.finish_auth()
        self.confirm_password()
        store.finish_run(self.tasks()[0]["last_run_id"], status="success")
        self.assertEqual("partial_success", db.get_job(self.job["id"])["status"])

    def test_progress_keeps_waiting_even_after_authentication_completion_event(self):
        self.invoke()
        db.finish_job_progress(self.job["id"], success=True)
        self.finish_auth()
        progress = store.get_run_progress(self.parent_id, self.parent_run_id)
        self.assertEqual("waiting", progress["outcome"]["status"])
        self.assertEqual(self.tasks()[0]["id"], progress["outcome"]["child_tasks"][0]["task_id"])

    def test_rebuilding_projection_does_not_duplicate_completion_events(self):
        self.invoke()
        self.finish_auth()
        self.confirm_password()
        store.finish_run(self.tasks()[0]["last_run_id"], status="success")
        before = store.get_task(self.parent_id)["events"]
        store.sync_registration_job(self.job["id"])
        after = store.get_task(self.parent_id)["events"]
        self.assertEqual(
            len([event for event in before if event["event_type"] == "task.completion_updated"]),
            len([event for event in after if event["event_type"] == "task.completion_updated"]),
        )

    def test_completion_refreshes_batch_without_perpetual_projection_queue(self):
        self.invoke()
        self.finish_auth()
        self.confirm_password()
        store.finish_run(self.tasks()[0]["last_run_id"], status="success")
        completed_at = self.parent()["completed_at"]
        store.sync_registration_job(self.job["id"])
        self.assertEqual(completed_at, self.parent()["completed_at"])
        drain_projection_queue(limit=20)
        self.assertEqual([], drain_projection_queue(limit=20))
        batch_id = self.parent()["batch_id"]
        batch = next(row for row in store.list_batches() if row["id"] == batch_id)
        self.assertEqual(1, batch["success_count"])

    def test_cancelling_resume_does_not_create_an_automatic_password_task(self):
        db.update_job(self.job["id"], status="stopping")
        self.invoke()
        self.assertEqual([], self.tasks())

    def test_queue_failure_keeps_registration_core_and_reports_classified_error(self):
        from core.storage.operations import registration_completion

        with patch.object(registration_completion, "enqueue", side_effect=RuntimeError("合成存储异常")):
            result = self.invoke()
        self.assertTrue(result["core_persisted"])
        self.assertTrue(result["registration_success"])
        self.assertEqual("registration_completion_dispatch_failed", result["cause_code"])
        self.assertEqual("fixture-token", db.get_account(self.account_id)["access_token"])

    def test_password_failure_keeps_token_and_reports_child_error(self):
        self.invoke()
        self.assertEqual(1, len(self.tasks()))
        child = self.tasks()[0]
        self.finish_auth()
        store.finish_run(child["last_run_id"], status="failed", error="password_setup_network_failed")
        parent = self.parent()
        self.assertEqual("partial_success", parent["status"])
        self.assertEqual("password_setup_network_failed", parent["error_code"])
        self.assertEqual("fixture-token", db.get_account(self.account_id)["access_token"])
        self.invoke()
        self.assertEqual(1, len(store.get_task(child["id"], include_events=False)["runs"]))
