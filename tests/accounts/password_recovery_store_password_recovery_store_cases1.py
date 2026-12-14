from __future__ import annotations
from tests.storage_support import internal_projection_commands as projection_commands
import json
from unittest.mock import patch
from core.auth.browser.browser_submission import BrowserSubmissionReceipt, record_browser_submission_fact, unresolved_submission_ids
from core.storage import registration
from core.storage.operations import store as operations
from core.storage.registration import jobs
from tests.storage_support import account_record_fixtures
from tests.storage_support import password_recovery_store_password_recovery_store_cases1_scenario
from tests.storage_support import password_recovery_store_password_recovery_store_cases1_nested_scenario

"""密码恢复凭据与事务边界的真实隔离 PostgreSQL 验证。"""



class Password_Recovery_StoreCases1:
    def test_candidate_refresh_commits_password_recovery_and_only_related_receipt_atomically(self):
        session, driver = self._candidate_session()
        old = self._login_receipt(driver)
        new = self._login_receipt(driver, success=True)
        otp = BrowserSubmissionReceipt(kind="resume_login", stage="email_otp", endpoint_kind="otp_submit", http_method="POST")
        record_browser_submission_fact(driver, "dispatch_intent", receipt=otp)
        record_browser_submission_fact(driver, "unknown", receipt=otp, result="unknown")
        with self.assertRaisesRegex(ValueError, "原密码不匹配"):
            registration.supersede_saved_password_login_submission(**driver._registration_fact_context,
                email=self.email, password="New-login-2", submission_id=old.submission_id,
                replacement_submission_id=new.submission_id)
        self.assertEqual("New-login-2", self._confirm_candidate(session, driver, new, old))
        self.assertEqual("confirmed", session.checkpoint.state)
        self.assertEqual("superseded", old.phase)
        self.assertEqual("New-login-2", self._private()["password"])
        self.assertEqual("New-login-2", json.loads(account_record_fixtures.snapshot_account(self.account_id)["extra_json"])["account_password"])
        facts = self._private()["submission_facts"]
        self.assertEqual({otp.submission_id}, unresolved_submission_ids(facts))
        self.assertNotIn("memory-only-request", json.dumps(facts))
        self._confirm_candidate(session, driver, new, old)
        self.assertEqual(1, sum(f["phase"] == "superseded" for f in self._private()["submission_facts"]))

    def test_candidate_first_login_requires_its_own_persisted_success_fact(self):
        session, driver = self._candidate_session()
        receipt = self._login_receipt(driver, success=True)
        self.assertEqual("New-login-2", self._confirm_candidate(session, driver, receipt))
        self.assertEqual("confirmed", session.checkpoint.state)
        self.assertFalse(any(f["phase"] == "superseded" for f in self._private()["submission_facts"]))

    def test_candidate_mixed_case_owner_and_input_email_confirm_real_store(self):
        self.owner = {**self.owner, "email": " Recover@Example.Test "}
        session, driver = self._candidate_session()
        receipt = self._login_receipt(driver, success=True)
        self.assertEqual("recover@example.test", session.checkpoint.email)
        self.assertEqual("New-login-2", session.confirm_candidate_login(driver, email=" RECOVER@example.TEST ",
            password="New-login-2", receipt=receipt))
        self.assertEqual("confirmed", session.checkpoint.state)
        self.assertEqual("New-login-2", self._private()["password"])
        self.assertEqual("New-login-2", json.loads(account_record_fixtures.snapshot_account(self.account_id)["extra_json"])["account_password"])

    def test_candidate_fact_failure_rolls_back_every_write_and_memory(self):
        session, driver = self._candidate_session()
        old, new = self._login_receipt(driver), self._login_receipt(driver, success=True)
        before = session.checkpoint
        checkpoint = self.store._checkpoint
        def fail_after_writes(row, cipher):
            if row["state"] == "confirmed":
                raise RuntimeError("提交前失败")
            return checkpoint(row, cipher)
        with patch.object(self.store, "_checkpoint", side_effect=fail_after_writes):
            with self.assertRaisesRegex(RuntimeError, "提交前失败"):
                self._confirm_candidate(session, driver, new, old)
        self.assertEqual(before, session.checkpoint)
        self.assertEqual("unknown", old.phase)
        self.assertEqual("unknown", self.store.get_password_recovery(before.recovery_id, **self.owner).state)
        self.assertEqual("Old-login-1", self._private()["password"])
        self.assertEqual("Old-login-1", json.loads(account_record_fixtures.snapshot_account(self.account_id)["extra_json"])["account_password"])
        self.assertFalse(any(f["phase"] == "superseded" for f in self._private()["submission_facts"]))

    def test_candidate_late_original_terminal_is_kept(self):
        session, driver = self._candidate_session()
        old, new = self._login_receipt(driver), self._login_receipt(driver, success=True)
        record_browser_submission_fact(driver, "rejected", receipt=old, result="failure", http_status=401)
        self._confirm_candidate(session, driver, new, old)
        self.assertEqual("rejected", old.phase)
        self.assertFalse(any(f["phase"] == "superseded" for f in self._private()["submission_facts"]))

    def test_candidate_dom_confirmation_can_precede_paired_response_fact(self):
        session, driver = self._candidate_session()
        receipt = BrowserSubmissionReceipt(kind="resume_login", stage="login_password",
            endpoint_kind="password_submit", http_method="POST", dispatch_target_id="fixture-target")
        record_browser_submission_fact(driver, "dispatch_intent", receipt=receipt)
        record_browser_submission_fact(driver, "confirmed", receipt=receipt, result="success")
        receipt.dispatch_target_id = "fixture-target"
        receipt.request_binding = receipt.response_binding = ("fixture-target", "late-memory-request")
        record_browser_submission_fact(driver, "request_observed", receipt=receipt)
        record_browser_submission_fact(driver, "response_observed", receipt=receipt, http_status=200)
        receipt.http_status = 200
        self._confirm_candidate(session, driver, receipt)
        self.assertEqual("confirmed", session.checkpoint.state)
        confirmed = next(f for f in self._private()["submission_facts"] if f["phase"] == "confirmed")
        self.assertIsNone(confirmed["http_status"])

    def test_candidate_rechecks_durable_network_facts_and_same_run_before_any_write(self):
        session, driver = self._candidate_session()
        old, new = self._login_receipt(driver), self._login_receipt(driver, success=True)
        before = self._private()["submission_facts"]
        bad_histories = [
            [f for f in before if f["submission_id"] != new.submission_id or f["phase"] != "confirmed"],
            [f for f in before if f["submission_id"] != new.submission_id or f["phase"] != "request_observed"],
            [f for f in before if f["submission_id"] != new.submission_id or f["phase"] != "response_observed"],
            [{**f, "http_status": 401} if f["submission_id"] == new.submission_id and f["phase"] == "response_observed" else f for f in before],
            [{**f, "run_id": self.owner["registration_run_id"] + 1} if f["submission_id"] == old.submission_id else f for f in before],
        ]
        for facts in bad_histories:
            with self.subTest(phases=[f["phase"] for f in facts]):
                password_recovery_store_password_recovery_store_cases1_nested_scenario.candidate_rechecks_durable_network_facts_and_same_run_before_any_write_database_44(facts, self.attempt_id)
                with self.assertRaisesRegex(self.store.PasswordRecoveryError, "candidate_login_fact_invalid"):
                    self._confirm_candidate(session, driver, new, old)
                self.assertEqual("unknown", old.phase)
                self.assertEqual("unknown", session.checkpoint.state)
                self.assertEqual("Old-login-1", self._private()["password"])
                self.assertEqual("Old-login-1", json.loads(account_record_fixtures.snapshot_account(self.account_id)["extra_json"])["account_password"])

    def test_candidate_storage_rechecks_execution_version_job_and_original_password(self):
        session, driver = self._candidate_session()
        old, new = self._login_receipt(driver), self._login_receipt(driver, success=True)
        checkpoint = session.checkpoint
        parameters = dict(self.owner, expected_version=checkpoint.version, state="confirmed", confirmation="candidate_login",
            candidate_login_submission_id=new.submission_id, candidate_login_original_submission_id=old.submission_id,
            candidate_login_job_id=driver._registration_fact_context["job_id"])
        for changes in ({"expected_version": checkpoint.version - 1}, {"operation_execution_id": "stale"},
                        {"registration_execution_id": "stale"}, {"candidate_login_job_id": 999999},
                        {"candidate_login_submission_id": "unrelated-submission"}):
            with self.subTest(changes=changes), self.assertRaises(self.store.PasswordRecoveryError):
                self.store.transition_password_recovery(checkpoint.recovery_id, **{**parameters, **changes})
        for password in ("Other-password-3", "New-login-2"):
            account_record_fixtures.update_account(self.account_id, {"extra_json": json.dumps({"account_password": password})})
            with self.subTest(password_changed=True), self.assertRaisesRegex(self.store.PasswordRecoveryError, "password_conflict"):
                self.store.transition_password_recovery(checkpoint.recovery_id, **parameters)
        self.assertEqual("Old-login-1", self._private()["password"])
        self.assertEqual("unknown", self.store.get_password_recovery(checkpoint.recovery_id, **self.owner).state)
        self.assertEqual("unknown", old.phase)

    def test_candidate_late_terminal_after_commit_never_downgrades_memory(self):
        session, driver = self._candidate_session()
        old, new = self._login_receipt(driver), self._login_receipt(driver, success=True)
        transition = self.store.transition_password_recovery
        def late_rejection(*args, **kwargs):
            result = transition(*args, **kwargs)
            record_browser_submission_fact(driver, "rejected", receipt=old, result="failure", http_status=401)
            return result
        with patch.object(self.store, "transition_password_recovery", side_effect=late_rejection):
            self._confirm_candidate(session, driver, new, old)
        self.assertEqual("rejected", old.phase)
        self.assertEqual("confirmed", session.checkpoint.state)
        self.assertNotIn(old.submission_id, unresolved_submission_ids(self._private()["submission_facts"]))

    def test_real_retry_job_without_execution_id_can_prepare_resume_and_confirm(self):
        run = registration.get_run(self.owner["registration_run_id"])
        job = jobs.get_job(int(run["job_id"]))
        self.assertIsNone(job.get("execution_id"))
        self.assertIsNone(registration.get_attempt(self.attempt_id).get("active_execution_id"))
        self.assertNotEqual(self.owner["registration_execution_id"], job["job_uuid"])
        self.assertIsNone(self.store.resume_password_recovery(**self.owner))
        cp = self._transition(self._prepare(), "started")
        self.assertEqual(cp.recovery_id, self.store.resume_password_recovery(**self.owner).recovery_id)
        self.assertEqual("confirmed", self._transition(cp, "confirmed", confirmation="candidate_login").state)

    def test_batch_projection_keeps_current_retry_password_recovery_active(self):
        operation_run = operations.get_run(self.owner["operation_run_id"])
        task = operations.find_task_by_source("registration_chains", f"{self.root_job_id}:registration_resume")
        self.assertEqual("running", operation_run["status"])
        projection_commands.project_claimed_batch({
            "batch_id": task["batch_id"], "batch_source_system": "registration_batches",
        })
        self.assertIsNone(self.store.resume_password_recovery(**self.owner))
        self.assertEqual("running", operations.get_run(self.owner["operation_run_id"])["status"])
        self.assertEqual("running", registration.get_run(self.owner["registration_run_id"])["status"])
        cp = self._transition(self._prepare(), "started")
        projection_commands.project_claimed_batch({
            "batch_id": task["batch_id"], "batch_source_system": "registration_batches",
        })
        self.assertEqual("confirmed", self._transition(cp, "confirmed", confirmation="candidate_login").state)

    def test_batch_projection_repairs_finished_job_without_closing_new_retry(self):
        old_owner = self.owner
        old_run = registration.get_run(old_owner["registration_run_id"])
        jobs.update_job(int(old_run["job_id"]), status="failed")
        registration.finish_run(int(old_run["id"]), status="failed", error_message="上一轮已失败")
        self.owner = self._registration_owner()
        task = operations.find_task_by_source("registration_chains", f"{self.root_job_id}:registration_resume")
        password_recovery_store_password_recovery_store_cases1_scenario.batch_projection_repairs_finished_job_without_closing_new_retry_database_7(old_owner)
        projection_commands.project_claimed_batch({
            "batch_id": task["batch_id"], "batch_source_system": "registration_batches",
        })
        self.assertEqual("failed", operations.get_run(old_owner["operation_run_id"])["status"])
        self.assertEqual("running", operations.get_run(self.owner["operation_run_id"])["status"])
        self.assertIsNone(self.store.resume_password_recovery(**self.owner))

    def test_batch_projection_does_not_assign_unlinked_historical_fact(self):
        task = operations.find_task_by_source("registration_chains", f"{self.root_job_id}:registration_resume")
        password_recovery_store_password_recovery_store_cases1_scenario.batch_projection_does_not_assign_unlinked_historical_fact_database_2(self.attempt_id)
        projection_commands.project_claimed_batch({
            "batch_id": task["batch_id"], "batch_source_system": "registration_batches",
        })
        self.assertEqual("running", operations.get_run(self.owner["operation_run_id"])["status"])
        self.assertIsNone(self.store.resume_password_recovery(**self.owner))

    def test_batch_projection_does_not_close_native_run_from_registration_history(self):
        task = operations.find_task_by_source("registration_chains", f"{self.root_job_id}:registration_resume")
        password_recovery_store_password_recovery_store_cases1_scenario.batch_projection_does_not_close_native_run_from_registration_history_database_2(self.owner)
        projection_commands.project_claimed_batch({
            "batch_id": task["batch_id"], "batch_source_system": "registration_batches",
        })
        self.assertEqual("running", operations.get_run(self.owner["operation_run_id"])["status"])

    def test_batch_projection_keeps_matching_unknown_result_attention_required(self):
        task = operations.find_task_by_source("registration_chains", f"{self.root_job_id}:registration_resume")
        registration.finish_run(self.owner["registration_run_id"], status="request_unknown")
        projection_commands.project_claimed_batch({
            "batch_id": task["batch_id"], "batch_source_system": "registration_batches",
        })
        self.assertEqual("attention_required", operations.get_run(self.owner["operation_run_id"])["status"])
        with self.assertRaisesRegex(self.store.PasswordRecoveryError, "operation_inactive"):
            self.store.resume_password_recovery(**self.owner)

    def test_batch_projection_keeps_other_task_run_active_in_same_attempt(self):
        previous = registration.get_run(self.owner["registration_run_id"])
        jobs.update_job(int(previous["job_id"]), status="failed")
        registration.finish_run(int(previous["id"]), status="failed")
        job, created = jobs.create_retry_job(
            int(previous["job_id"]), job_type="twofa_retry", email_source="outlook",
            email=self.email, account_id=self.account_id,
        )
        self.assertTrue(created)
        current = self._start_job_run(job)
        task = operations.find_task_by_source("registration_chains", f"{self.root_job_id}:twofa_retry")
        projection_commands.project_claimed_batch({
            "batch_id": task["batch_id"], "batch_source_system": "registration_batches",
        })
        self.assertEqual(self.attempt_id, registration.get_run(current["run_id"])["attempt_id"])
        self.assertEqual("running", operations.get_run(task["last_run_id"])["status"])
