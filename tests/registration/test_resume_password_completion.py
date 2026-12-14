"""续跑取得 Token 后自动补密码，并持久关联原执行的真实结果。"""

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
from tests.registration.resume_password_completion_resumepasswordcompletiontests_cases1 import (
    ResumePasswordCompletionTestsCases1,
)
from tests.registration.resume_password_completion_resumepasswordcompletiontests_cases2 import (
    ResumePasswordCompletionTestsCases2,
)


class ResumePasswordCompletionTests(
    ResumePasswordCompletionTestsCases1, ResumePasswordCompletionTestsCases2, PostgresTestCase
):
    def setUp(self):
        self.enterContext(patch.object(task_gateway, "notify_dispatch"))
        self.enterContext(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(account_task_store, "_READY_KEY", ""))
        account_task_store.init()
        store.reset_ready()
        store.init()
        self.settings = {
            "password_enabled": True,
            "password_driver": "protocol",
            "password_proxy_mode": "pool",
            "twofa_enabled": False,
            "plan_check_enabled": False,
            "codex_enabled": False,
        }
        self.enterContext(patch("config.account.completion_settings", return_value=self.settings))
        self.enterContext(patch.dict("os.environ", {"TURB_BROWSER_ENABLED": "false"}))
        self.email = "resume-completion@example.test"
        self.account_id = team_registration_records.create_account(
            {
                "email": self.email,
                "access_token": "fixture-token",
                "plan_check_status": "success",
                "extra_json": {"account_password": "fixture-candidate", "account_password_state": "candidate"},
            }
        )
        self.root = db.create_job("outlook")
        db.update_job(self.root["id"], status="failed", email=self.email, account_id=self.account_id)
        registration.finish_run(registration.list_runs(self.root["attempt_id"])[0]["id"], status="failed")
        self.job, _ = db.create_retry_job(
            self.root["id"],
            job_type="registration_resume",
            email_source="outlook",
            email=self.email,
            account_id=self.account_id,
            data={
                "config_snapshot": {
                    "password_enabled": True,
                    "plan_check_enabled": False,
                    "twofa_enabled": False,
                    "codex_enabled": False,
                    "registration_driver": "protocol_oss_2",
                }
            },
        )
        self.run = registration.start_run(
            self.job["attempt_id"],
            job_id=self.job["id"],
            action_type="registration_resume",
            execution_id="fixture-resume",
            initial_status="running",
        )
        db.update_job(self.job["id"], status="running")
        parent = store.find_task_by_source("registration_chains", f"{self.root['id']}:registration_resume")
        self.parent_id = parent["id"]
        self.parent_run_id = store.get_task(self.parent_id, include_events=False)["last_run_id"]
        self.result = {
            "success": True,
            "registration_success": True,
            "core_persisted": True,
            "postprocess_success": False,
            "partial_success": True,
            "account_id": self.account_id,
            "email": self.email,
            "access_token": "fixture-token",
            "cause_code": "registration_password_unconfirmed",
            "error": "原密码尚未确认生效",
        }

    def invoke(self, *, driver="protocol_oss_2", enabled=True, result=None):
        context = SimpleNamespace(
            attempt_id=self.job["attempt_id"],
            run_id=self.run["id"],
            execution_id="fixture-resume",
            job_id=self.job["id"],
        )
        with patch.object(service, "_THREAD_CTX", context):
            return standalone._run_registration_with_facts(
                lambda **kwargs: dict(self.result if result is None else result),
                {"email": self.email, "registration_options": {"password_enabled": enabled}},
                entrypoint="protocol_cli",
                driver_name=driver,
            )

    def tasks(self):
        return [item for item in store.list_tasks(page_size=100)["items"] if item["task_type"] == "password_setup"]

    def finish_auth(self, error="registration_password_unconfirmed: 原密码尚未确认生效"):
        registration.finish_run(self.run["id"], status="partial_success")
        db.update_job(self.job["id"], status="partial_success", error=error, completed_at="2026-11-17T01:08:00Z")

    def confirm_password(self):
        team_registration_records.update_account(
            self.account_id,
            changes={
                "extra_json": {"account_password": "fixture-confirmed", "account_password_state": "confirmed"},
            },
        )

    def parent(self):
        return store.get_task(self.parent_id, include_events=False)

    def register_runtime_handlers(self):
        from webui import runtime

        install_native_settlement_fixture(self)
        with patch.object(operation_handlers, "_RUNTIME_HANDLERS_REGISTERED", False):
            runtime._register_runtime_handlers()
