"""注册补跑测试的来源、账号和任务装配。"""
from __future__ import annotations
from unittest.mock import patch
from core import account_task_store, db
from core.operations import task_gateway
from core.storage import registration
from core.storage.operations import store as operation
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures
from tests.storage_support import operations_followup_facts as fixture
from tests.storage_support import operations_account_facts as account_fixture


class RegistrationFollowupFixture(PostgresTestCase):
    def setUp(self):
        self.enterContext(patch.object(task_gateway, "notify_dispatch"))
        self.enterContext(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(account_task_store, "_READY_KEY", ""))
        account_task_store.init()
        account_fixture.reset_records()
        operation.reset_ready()
        operation.init()

        self.email = "registration-followup-closeout@example.test"
        self.account_id = record_fixtures.create_account({
            "email": self.email,
            "access_token": "fixture-access-token",
            "extra_json": {
                "account_password": "fixture-password",
                "account_password_state": "confirmed",
            },
            "plan_check_status": "success",
            "totp_secret": "fixture-totp-secret",
            "codex_status": "success",
        })
        self.snapshot = {
            "password_enabled": True,
            "plan_check_enabled": True,
            "twofa_enabled": True,
            "codex_enabled": False,
            "password_driver": "protocol",
            "twofa_driver": "protocol",
        }

        root = db.create_job("outlook")
        db.update_job(root["id"], status="failed", email=self.email, account_id=self.account_id)
        registration.finish_run(registration.list_runs(root["attempt_id"])[0]["id"], status="failed")

        self.job, _ = db.create_retry_job(
            root["id"],
            job_type="registration_resume",
            email_source="outlook",
            email=self.email,
            account_id=self.account_id,
            data={
                "config_snapshot": dict(self.snapshot),
                "progress_steps": {
                    "twofa": {"state": "failed", "detail": "历史 2FA 失败"},
                },
            },
        )
        self.run = registration.start_run(
            self.job["attempt_id"],
            job_id=self.job["id"],
            action_type="registration_resume",
            execution_id="fixture-registration-followup",
            initial_status="running",
        )
        registration.finish_run(
            self.run["id"],
            status="partial_success",
            error_code="twofa_setup_failed",
            error_message="历史 2FA 失败",
        )
        db.update_job(
            self.job["id"],
            status="partial_success",
            email=self.email,
            account_id=self.account_id,
            error="历史 2FA 失败",
        )
        record_fixtures.update_registration_job(self.job["id"], {
            "progress_steps": {
                "twofa": {"state": "failed", "detail": "历史 2FA 失败"},
            },
        })

        parent = operation.find_task_by_source(
            "registration_chains",
            f"{root['id']}:registration_resume",
            include_runs=True,
        )
        self.assertIsNotNone(parent)
        self.parent_id = int(parent["id"])
        self.parent_run_id = int(operation.get_task(self.parent_id, include_events=False)["last_run_id"])
        operation.append_runtime_event(
            self.parent_run_id,
            stage="twofa",
            state="failed",
            level="ERROR",
            message="历史 2FA 失败",
        )


    def enqueue_child(self, *, source_job_id: int | None = None, source_tag: str = "") -> dict:
        job_id = int(source_job_id or self.job["id"])
        settings = dict(self.snapshot)
        source_suffix = source_tag or str(job_id)
        return task_gateway.submit_durable_operation(
            task_type="account_setup_retry",
            account_id=self.account_id,
            email=self.email,
            trigger="registration_job_retry",
            source_system="webui_runtime",
            source_id=f"registration-account-setup:{source_suffix}",
            parent_task_id=self.parent_id,
            resource_family="openai_interactive",
            data={
                "steps": ["twofa"],
                "required_steps": ["twofa"],
                "task_trigger": "registration_job_retry",
                "source_job_id": job_id,
            },
            config_snapshot=settings,
            config_allowlist=tuple(settings),
            dispatch=False,
        )


    def enqueue_plan_check(self) -> dict:
        settings = dict(self.snapshot)
        return task_gateway.submit_durable_operation(
            task_type="plan_check",
            account_id=self.account_id,
            email=self.email,
            trigger="registration_job_retry_plan_check",
            source_system="native_operations",
            source_id=f"registration-plan-check:{self.job['id']}",
            resource_family="openai_interactive",
            data={
                "task_trigger": "registration_job_retry_plan_check",
                "source_job_id": int(self.job["id"]),
            },
            config_snapshot=settings,
            config_allowlist=tuple(settings),
            dispatch=False,
        )


    def enqueue_codex_retry(self) -> dict:
        settings = {**self.snapshot, "codex_enabled": True}
        return task_gateway.submit_durable_operation(
            task_type="codex_retry",
            account_id=self.account_id,
            email=self.email,
            trigger="registration_job_retry_codex",
            source_system="native_operations",
            source_id=f"registration-codex-retry:{self.job['id']}",
            parent_task_id=self.parent_id,
            resource_family="openai_interactive",
            data={
                "task_trigger": "registration_job_retry_codex",
                "source_job_id": int(self.job["id"]),
            },
            config_snapshot=settings,
            config_allowlist=tuple(settings),
            dispatch=False,
        )


    def parent(self) -> dict:
        return operation.get_task(self.parent_id, include_events=True)


    def persisted_task_run(self, task_id: int, run_id: int) -> tuple[dict, dict]:
        return fixture.persisted_task_run(task_id, run_id)
