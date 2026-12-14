"""原注册缺项使用真实原生 Run 和账号租约，禁止把其它活动操作当作补全成功。"""
import tempfile
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from core import db, account_task_store
from core.registration import service
from core.accounts import operation_handlers
from core.operations import run_log as task_run_log, task_gateway
from core.storage import records
from core.storage.operations import store
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture
from webui import runtime
from tests.storage_support import other_records


class RegistrationNativeSetupTests(PostgresTestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self._close_test_resources)
        log_root = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.stack.enter_context(patch.object(task_run_log, "_LOG_ROOT", log_root))
        self.stack.enter_context(patch.object(task_run_log, "_TASK_LOG_ROOT", log_root / "tasks"))
        self.stack.enter_context(patch.dict("os.environ", {"OPERATION_TASK_DB_SCHEMA": self.schema}))
        self.stack.enter_context(patch.object(task_gateway, "notify_dispatch"))
        self.stack.enter_context(patch("config.account.ACCOUNT_2FA_BROWSER_FALLBACK_ENABLED", False))
        self.stack.enter_context(patch.dict("os.environ", {"TURB_BROWSER_ENABLED": "false"}))
        self.stack.enter_context(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.stack.enter_context(patch.object(account_task_store, "_READY_KEY", ""))
        account_task_store.init()
        # TRUNCATE removes the capability marker but retains startup readiness.
        store.reset_ready()
        store.init()
        install_native_settlement_fixture(self)
        self.account_id = other_records.create_account( {
            "email": "required-password@example.test", "access_token": "fixture-at",
            "totp_secret": "fixture-totp", "plan_check_status": "success",
        })
        self.source = {"id": 91, "attempt_id": 11, "email": "required-password@example.test"}
        self.snapshot = {"registration_driver": "protocol_oss_2", "password_enabled": True,
                         "twofa_enabled": True, "twofa_driver": "protocol", "plan_check_enabled": True}
        with patch.object(operation_handlers, "_RUNTIME_HANDLERS_REGISTERED", False):
            runtime._register_runtime_handlers()

    def tearDown(self):
        self._close_test_resources()

    def _close_test_resources(self):
        fixture = getattr(self, "settlement_fixture", None)
        if fixture is not None:
            fixture.close()
        self.stack.close()

    def submit(self, snapshot=None):
        return service._submit_registration_account_setup(
            self.source, db.get_account(self.account_id), snapshot or self.snapshot,
        )

    def test_protocol_repair_executes_with_real_run_and_lease_without_browser(self):
        queued = self.submit()
        self.assertTrue(queued["ok"], queued)
        run = store.get_run(queued["run_id"])
        self.assertEqual(["password"], run["data"]["steps"])
        self.assertEqual("protocol", run["data"]["config_snapshot"]["password_driver"])

        def worker(email, **kwargs):
            fence = kwargs["execution_fence"]
            self.assertEqual(queued["run_id"], fence["run_id"])
            self.assertTrue(fence["execution_id"])
            self.assertTrue(fence["lease_token"])
            records.patch_row(records.ACCOUNTS, self.account_id, changes={
                "extra_json": {"account_password": "fixture-confirmed", "account_password_state": "confirmed"},
            })
            outcome = {"ok": True, "status": "success", "remote_receipt_state": "confirmed",
                       "mutation_submitted": True, "password_added": True}
            return {"ok": True, "status": "success", "password_driver": "protocol",
                    "password_setup": outcome, "step_results": {"password": outcome}}

        with patch.object(runtime.codex_retry_service, "run_twofa_worker", side_effect=worker):
            result = task_gateway._execute_operation_handler("account_setup_retry", queued["run_id"])
        self.assertEqual("success", result["status"], result)
        self.assertEqual("success", store.get_run(queued["run_id"])["status"])
        self.assertTrue(db.get_account(self.account_id)["totp_secret"])

    def test_unrelated_active_task_is_not_reported_as_successful_setup_submission(self):
        store.create_runtime_task(task_type="token_refresh", account_id=self.account_id,
                                  email=self.source["email"], source_system="native_operations",
                                  source_id="other-auth", resource_family="openai_interactive")
        result = self.submit()
        self.assertFalse(result["ok"], result)
        self.assertEqual(409, result["status"])
        self.assertIn("尚未入队", result["error"])
        self.assertIsNone(store.find_task_by_source("webui_runtime", "registration-account-setup:91"))

    def test_terminal_retry_captures_new_driver_and_country_in_same_task(self):
        first = self.submit()
        store.finish_run(first["run_id"], status="failed", error="fixture-network")
        snapshot = dict(self.snapshot, registration_driver="roxy", twofa_driver="browser",
                        retry_proxy_country_override="JP")
        with patch.dict("os.environ", {"TURB_BROWSER_ENABLED": "true"}):
            second = self.submit(snapshot)
        self.assertTrue(second["ok"], second)
        self.assertEqual(first["task_id"], second["task_id"])
        self.assertNotEqual(first["run_id"], second["run_id"])
        run = store.get_run(second["run_id"])
        self.assertEqual("JP", run["data"]["proxy_country_override"])
        self.assertEqual("roxy", run["data"]["config_snapshot"]["password_driver"])
        self.assertEqual(["password"], run["data"]["required_steps"])

    def test_same_active_repair_is_reused_without_new_run(self):
        first = self.submit()
        second = self.submit()
        self.assertTrue(second["ok"], second)
        self.assertTrue(second["reused"])
        self.assertEqual(first["run_id"], second["run_id"])
        self.assertEqual(1, len(store.get_task(first["task_id"])["runs"]))

    def create_source_job(self, *, resume=False):
        root = db.create_job("outlook")
        db.update_job(root["id"], status="partial_success", email=self.source["email"],
                      account_id=self.account_id)
        source = root
        if resume:
            source, _ = db.create_retry_job(
                root["id"], job_type="registration_resume", email_source="outlook",
                email=self.source["email"], account_id=self.account_id,
            )
            db.update_job(source["id"], status="partial_success")
        self.source = db.get_job(source["id"])
        kind = "registration_resume" if resume else "registration"
        return store.find_task_by_source("registration_chains", f"{root['id']}:{kind}")

    def test_manual_setup_links_registration_chain_parent_and_persists_child_id(self):
        parent = self.create_source_job()
        queued = self.submit()
        child = store.get_task(queued["task_id"], include_events=False)
        self.assertEqual(parent["id"], child["parent_task_id"])
        self.assertEqual(parent["root_task_id"], child["root_task_id"])
        self.assertEqual(queued["task_id"], db.get_job(self.source["id"])["registration_account_task_id"])

    def test_resume_setup_links_source_run_parent_instead_of_registration_root(self):
        parent = self.create_source_job(resume=True)
        queued = self.submit()
        child = store.get_task(queued["task_id"], include_events=False)
        self.assertEqual(parent["id"], child["parent_task_id"])
        self.assertEqual(parent["root_task_id"], child["root_task_id"])

    def test_reused_and_retried_setup_keep_persistent_job_binding(self):
        parent = self.create_source_job()
        first = self.submit()
        reused = self.submit()
        store.finish_run(first["run_id"], status="failed", error="fixture-network")
        retried = self.submit()
        self.assertEqual(first["task_id"], reused["task_id"])
        self.assertEqual(first["task_id"], retried["task_id"])
        self.assertEqual(parent["id"], store.get_task(retried["task_id"])["parent_task_id"])
        self.assertEqual(retried["task_id"], db.get_job(self.source["id"])["registration_account_task_id"])

    def test_explicit_retry_links_previously_unparented_repair_without_replacing_run(self):
        parent = self.create_source_job()
        orphan = store.create_runtime_task(
            task_type="account_setup_retry", account_id=self.account_id, email=self.source["email"],
            source_system="webui_runtime", source_id=f"registration-account-setup:{self.source['id']}",
            resource_family="openai_interactive",
            data={"steps": ["password"], "config_snapshot": {
                "password_driver": "protocol", "twofa_driver": "protocol",
            }},
        )
        queued = self.submit()
        self.assertTrue(queued["reused"], queued)
        self.assertEqual(orphan["run"]["id"], queued["run_id"])
        child = store.get_task(queued["task_id"], include_events=False)
        self.assertEqual(parent["id"], child["parent_task_id"])
        self.assertEqual(parent["root_task_id"], child["root_task_id"])

    def test_terminal_setup_retry_reports_an_unrelated_new_active_run_as_conflict(self):
        first = self.submit()
        store.finish_run(first["run_id"], status="failed", error="fixture-network")
        store.create_runtime_task(task_type="token_refresh", account_id=self.account_id,
                                  email=self.source["email"], source_system="native_operations",
                                  source_id="new-active-refresh", resource_family="openai_interactive")
        result = self.submit()
        self.assertFalse(result["ok"], result)
        self.assertEqual(409, result["status"])
        self.assertTrue(result["busy"])
        self.assertEqual(1, len(store.get_task(first["task_id"])["runs"]))

    def test_account_bulk_does_not_count_unrelated_busy_as_a_reused_repair(self):
        from core.accounts import registration_retry

        projection = {self.account_id: {"active": False, "available": True,
                                      "source_job_id": self.source["id"], "action": "twofa"}}
        with patch.object(registration_retry, "project_accounts", return_value=projection), patch.object(
            registration_retry.registration_service, "retry_job", return_value={
                "ok": False, "busy": True, "error": "密码缺项尚未入队，可稍后重跑",
            },
        ):
            result = registration_retry.retry_accounts([self.account_id])
        self.assertEqual(0, result["reused_count"])
        self.assertEqual(0, result["started_count"])
        self.assertEqual(1, result["skipped_count"])
