"""按场景拆分的回归用例；由原测试类组合并收集。"""

from types import SimpleNamespace
from unittest.mock import patch
from core import account_task_store, db
from core.accounts import operation_handlers
from core.operations import task_gateway
from core.registration import service, standalone
from core.storage.operations import store
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture
from tests.storage_support import team_registration_records
from tests.storage_support import resume_password_completion_dbfacts1


class ResumePasswordCompletionTestsCases2:
    def test_successful_password_does_not_hide_another_postprocess_failure(self):
        team_registration_records.update_registration_job(
            self.job["id"],
            {
                "config_snapshot": {
                    **db.get_job(self.job["id"])["config_snapshot"],
                    "codex_enabled": True,
                }
            },
        )
        team_registration_records.update_account(self.account_id, {"codex_status": "failed"})
        self.result["error"] = "Codex 未完成：网络超时; 原密码尚未确认生效"
        self.invoke()
        self.assertEqual(1, len(self.tasks()))
        self.finish_auth(error=self.result["error"])
        self.confirm_password()
        store.finish_run(self.tasks()[0]["last_run_id"], status="success")
        parent = self.parent()
        self.assertEqual("partial_success", parent["status"])
        self.assertIn("Codex 未完成", parent["error_message"])
        self.assertNotIn("原密码尚未确认", parent["error_message"])

    def test_existing_manual_password_task_is_reused(self):
        queued = task_gateway.submit_durable_operation(
            task_type="password_setup",
            account_id=self.account_id,
            email=self.email,
            source_system="webui_runtime",
            source_id="manual-password",
            data={"steps": ["password"]},
        )
        self.invoke()
        self.assertEqual(1, len(self.tasks()))
        self.finish_auth()
        self.confirm_password()
        store.finish_run(queued["run_id"], status="success")
        self.assertEqual("success", self.parent()["status"])

    def test_interrupted_reused_child_updates_waiting_parent_on_startup(self):
        queued = task_gateway.submit_durable_operation(
            task_type="password_setup",
            account_id=self.account_id,
            email=self.email,
            source_system="webui_runtime",
            source_id="manual-interrupted-password",
            data={"steps": ["password"]},
        )
        self.invoke()
        self.finish_auth()
        self.assertEqual("waiting", self.parent()["status"])
        resume_password_completion_dbfacts1.facts_interrupted_reused_child_updates_waiting_parent_on_startup_1(queued)
        store.recover_interrupted_runtime_runs(stale_after_seconds=1)
        self.assertEqual("interrupted", store.get_run(queued["run_id"])["status"])
        self.assertEqual("partial_success", self.parent()["status"])
        self.assertEqual("worker_interrupted", self.parent()["error_code"])

    def test_unrelated_account_operation_does_not_lose_the_automatic_queue_item(self):
        task_gateway.submit_durable_operation(
            task_type="token_refresh",
            account_id=self.account_id,
            email=self.email,
            source_id="active-refresh",
        )
        self.invoke()
        self.assertEqual(1, len(self.tasks()))
        run = store.get_run(self.tasks()[0]["last_run_id"])
        scopes = task_gateway._operation_admission_arguments(run)["extra_scopes"]
        self.assertIn({"kind": "account", "key": f"{self.account_id}:openai_interactive", "limit": 1}, scopes)

    def test_late_child_does_not_overwrite_a_newer_registration_resume(self):
        self.invoke()
        self.assertEqual(1, len(self.tasks()))
        child = self.tasks()[0]
        self.finish_auth()
        db.create_retry_job(
            self.job["id"],
            job_type="registration_resume",
            email_source="outlook",
            email=self.email,
            account_id=self.account_id,
        )
        newest_run_id = self.parent()["last_run_id"]
        self.assertNotEqual(self.parent_run_id, newest_run_id)
        self.confirm_password()
        store.finish_run(child["last_run_id"], status="success")
        store.sync_registration_job(self.job["id"])
        parent = self.parent()
        self.assertEqual(newest_run_id, parent["last_run_id"])
        self.assertEqual("queued", parent["status"])
        self.assertEqual("partial_success", db.get_job(self.job["id"])["status"])

    def test_old_waiting_completion_cannot_hide_a_newer_terminal_resume(self):
        self.invoke()
        self.finish_auth()
        newer, _ = db.create_retry_job(
            self.job["id"],
            job_type="registration_resume",
            email_source="outlook",
            email=self.email,
            account_id=self.account_id,
        )
        latest_id = self.parent()["last_run_id"]
        self.confirm_password()
        db.update_job(newer["id"], status="success", error="", completed_at="2026-11-17T01:20:00Z")
        parent = self.parent()
        self.assertEqual(latest_id, parent["last_run_id"])
        self.assertEqual("success", parent["status"])
