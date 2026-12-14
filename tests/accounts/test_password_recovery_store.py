"""密码恢复凭据与事务边界的真实隔离 PostgreSQL 验证。"""
from __future__ import annotations

import importlib
import json
import os
import uuid
from types import SimpleNamespace
from unittest.mock import patch

from cryptography.fernet import Fernet

from core.auth.browser.browser_submission import BrowserSubmissionReceipt, record_browser_submission_fact
from core.auth.browser.password_recovery import PasswordRecoverySession
from core.storage import registration
from core.storage.operations import store as operations
from core.storage.registration import jobs
from tests.support_pg import PostgresTestCase
from tests.storage_support import account_record_fixtures
from tests.accounts.password_recovery_store_password_recovery_store_cases1 import Password_Recovery_StoreCases1
from tests.accounts.password_recovery_store_password_recovery_store_cases2 import Password_Recovery_StoreCases2
from tests.accounts.password_recovery_store_password_recovery_store_cases3 import Password_Recovery_StoreCases3
from tests.storage_support import password_recovery_store_scenario


class Password_Recovery_Store(Password_Recovery_StoreCases1, Password_Recovery_StoreCases2, Password_Recovery_StoreCases3, PostgresTestCase):
    def test_prepare_checkpoint_uses_mapped_entities_without_extra_queries(self):
        from tests.storage_support.orm_rows import mapped_operations, query_count
        self.store.init()
        with mapped_operations() as mapped, query_count() as count:
            checkpoint = self.store.prepare_password_recovery(candidate_factory=lambda: 'Synthetic-login-2', **self.owner)
        self.assertEqual(checkpoint.state, 'prepared')
        self.assertEqual(count.count, 8)
        self.assertEqual(mapped['write'], ['account_password_recoveries'])
        self.assertEqual(mapped['select'], ['operation_runs', 'operation_tasks', 'registration_attempts',
            'registration_runs', 'registration_jobs', 'registered_accounts', 'account_password_recoveries'])

    def setUp(self):
        try:
            self.store = importlib.import_module("core.storage.accounts.password_recovery")
        except ModuleNotFoundError:
            self.fail("尚未实现可恢复的私有密码存储")
        self.key = patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()})
        self.key.start()
        self.addCleanup(self.key.stop)
        operations.init()
        self.email = "recover@example.test"
        self.account_id = account_record_fixtures.create_account({
            "email": self.email, "access_token": "retained-token", "password": "mail-password",
            "extra_json": json.dumps({"account_password": "Old-login-1", "unrelated": "保留"}),
            "current_plan_type": "plus", "account_status": "active",
        })
        root = jobs.create_job("outlook", data={"registration_driver": "roxy"})
        self.root_job_id = int(root["id"])
        jobs.update_job(self.root_job_id, email=self.email, account_id=self.account_id, status="failed")
        self.attempt_id = int(jobs.get_job(self.root_job_id)["attempt_id"])
        first_run = registration.list_runs(self.attempt_id)[0]
        registration.finish_run(int(first_run["id"]), status="failed")
        password_recovery_store_scenario.setUp_database_14(self.account_id, self.attempt_id)
        self.owner = self._registration_owner()

    def _registration_owner(self):
        job, created = jobs.create_retry_job(
            self.root_job_id, job_type="registration_resume", email_source="outlook",
            email=self.email, account_id=self.account_id,
        )
        self.assertTrue(created)
        context = self._start_job_run(job)
        task = operations.find_task_by_source("registration_chains", f"{self.root_job_id}:registration_resume")
        operation_run = operations.get_run(int(task["last_run_id"]))
        self.assertEqual(str(job["id"]), operation_run["source_id"])
        self.assertEqual(job["job_uuid"], operation_run["execution_id"])
        return dict(email=self.email, account_id=self.account_id, purpose="registration",
                    operation_run_id=operation_run["id"], operation_execution_id=operation_run["execution_id"],
                    operation_lease_token=None, attempt_id=self.attempt_id, registration_run_id=context["run_id"],
                    registration_execution_id=context["execution_id"])

    def _start_job_run(self, job):
        from core.registration import service

        self.assertTrue(jobs.claim_job_for_execution(int(job["id"])))
        with patch.multiple(service._THREAD_CTX, job_id=int(job["id"]), attempt_id=None,
                            run_id=None, execution_id=None, create=True):
            context = service._ensure_registration_run_context(jobs.get_job(int(job["id"])))
        self.assertIsNotNone(context)
        return context

    def _operation_run(self, source, source_id, execution_id, action):
        return password_recovery_store_scenario._operation_run_database_1(action, execution_id, self.account_id, self.attempt_id, self.email, source, source_id)

    def _manual_owner(self):
        execution_id = uuid.uuid4().hex
        run_id = self._operation_run("account_action_tasks", uuid.uuid4().hex, execution_id, "password_change")
        token = operations.acquire_account_lease(account_id=self.account_id, run_id=run_id)
        return dict(email=self.email, account_id=self.account_id, purpose="manual",
                    operation_run_id=run_id, operation_execution_id=execution_id, operation_lease_token=token,
                    attempt_id=None, registration_run_id=None, registration_execution_id=None)

    def _prepare(self, owner=None):
        return self.store.prepare_password_recovery(**(owner or self.owner), candidate_factory=lambda: "New-login-2")

    def _transition(self, cp, state, owner=None, confirmation=None, version=None):
        return self.store.transition_password_recovery(cp.recovery_id, **(owner or self.owner),
                    expected_version=cp.version if version is None else version, state=state, confirmation=confirmation)

    def _private(self):
        return registration.get_private_resume_context(self.attempt_id, email=self.email)

    def _candidate_session(self):
        session = PasswordRecoverySession(**self.owner)
        session.prepare(lambda: "New-login-2")
        session.mark_started()
        session.mark_unknown()
        run = registration.get_run(self.owner["registration_run_id"])
        driver = SimpleNamespace(_registration_resume_login=True, _registration_fact_context={
            "attempt_id": self.attempt_id, "run_id": self.owner["registration_run_id"],
            "execution_id": self.owner["registration_execution_id"], "job_id": run["job_id"],
        })
        registration.save_password_checkpoint(**driver._registration_fact_context, email=self.email,
            password="Old-login-1", state="started")
        # 本组模拟尚在认证阶段的原身份续跑，保留账号已有 Token 供换密保留字段断言。
        password_recovery_store_scenario._candidate_session_database_8(self.attempt_id)
        return session, driver

    def _login_receipt(self, driver, *, success=False):
        receipt = BrowserSubmissionReceipt(kind="resume_login", stage="login_password",
            endpoint_kind="password_submit", http_method="POST")
        record_browser_submission_fact(driver, "dispatch_intent", receipt=receipt)
        if success:
            receipt.dispatch_target_id = "fixture-target"
            receipt.request_binding = receipt.response_binding = ("fixture-target", "memory-only-request")
            record_browser_submission_fact(driver, "request_observed", receipt=receipt)
            record_browser_submission_fact(driver, "response_observed", receipt=receipt, http_status=200)
            record_browser_submission_fact(driver, "confirmed", receipt=receipt, result="success")
        else:
            record_browser_submission_fact(driver, "unknown", receipt=receipt, result="unknown")
        return receipt

    def _confirm_candidate(self, session, driver, receipt, original=None):
        return session.confirm_candidate_login(driver, email=self.email, password="New-login-2",
                                               receipt=receipt, original=original)
