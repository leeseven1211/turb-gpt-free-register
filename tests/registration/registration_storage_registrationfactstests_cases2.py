"""按场景拆分的回归用例；由原测试类组合并收集。"""

from __future__ import annotations
from tests.storage_support import account_record_access
import json
import unittest
from core import db
from core.storage import records as record_store
from core.storage.operations import store as operation
from core.storage import registration
from core.auth.browser.browser_submission import (
    BrowserSubmissionReceipt,
    record_browser_submission_fact,
    unresolved_submission_ids,
)
from tests.support_pg import PostgresTestCase
from tests.storage_support import team_registration_records
from tests.storage_support import registration_storage_dbfacts1


class RegistrationFactsTestsCases2:
    def test_private_password_resume_can_continue_fresh_create_form_after_unknown(self):
        address = "resume-create-form@example.test"
        attempt = registration.create_attempt(address)
        attempt_id = int(attempt["id"])
        original = registration.start_run(
            attempt_id,
            execution_id="original-create",
            initial_status="running",
        )
        registration.save_password_checkpoint(
            attempt_id,
            email=address,
            password="OriginalSavedPass123!",
            state="started",
            run_id=original["id"],
            execution_id="original-create",
        )
        registration.record_submission_fact(
            attempt_id,
            submission_id="original-password",
            kind="password",
            stage="password_create",
            phase="unknown",
            endpoint_kind="password_submit",
            http_method="POST",
            run_id=original["id"],
            execution_id="original-create",
        )
        registration.finish_run(original["id"], status="failed")
        resumed = registration.start_run(
            attempt_id,
            action_type="registration_resume",
            execution_id="resume-create",
            initial_status="running",
        )
        registration.record_submission_fact(
            attempt_id,
            submission_id="resume-password",
            kind="resume_login",
            stage="password_create",
            phase="dispatch_intent",
            endpoint_kind="password_submit",
            http_method="POST",
            run_id=resumed["id"],
            execution_id="resume-create",
        )
        private = registration.get_private_resume_context(attempt_id, email=address)
        self.assertEqual(private["password"], "OriginalSavedPass123!")
        self.assertEqual(
            unresolved_submission_ids(private["submission_facts"]), {"original-password", "resume-password"}
        )
        self.assertIsNone(registration.get_attempt(attempt_id)["account_id"])

    def test_plain_registration_run_cannot_use_resume_kind_to_bypass_unknown(self):
        attempt = registration.create_attempt("plain-registration-fence@example.test")
        attempt_id = int(attempt["id"])
        run = registration.start_run(
            attempt_id,
            execution_id="plain-registration-execution",
            initial_status="running",
            action_type="registration",
        )
        registration.save_password_checkpoint(
            attempt_id,
            email="plain-registration-fence@example.test",
            password="SavedPass123!",
            state="started",
            run_id=int(run["id"]),
            execution_id="plain-registration-execution",
        )
        registration_storage_dbfacts1.facts_plain_registration_run_cannot_use_resume_kind_to_bypass_unknown_3(
            attempt_id
        )
        with self.assertRaises(ValueError):
            registration.record_submission_fact(
                attempt_id,
                submission_id="new-plain",
                kind="resume_login",
                stage="submit_email",
                phase="dispatch_intent",
                endpoint_kind="email_submit",
                run_id=int(run["id"]),
                execution_id="plain-registration-execution",
            )

    def test_resume_run_cannot_repeat_unknown_otp_resend_within_same_run(self):
        attempt = registration.create_attempt("resume-resend-fence@example.test")
        attempt_id = int(attempt["id"])
        run = registration.start_run(
            attempt_id,
            execution_id="resume-resend-execution",
            initial_status="running",
            action_type="registration_resume",
        )
        registration.save_password_checkpoint(
            attempt_id,
            email="resume-resend-fence@example.test",
            password="SavedPass123!",
            state="started",
            run_id=int(run["id"]),
            execution_id="resume-resend-execution",
        )
        registration_storage_dbfacts1.facts_resume_run_cannot_repeat_unknown_otp_resend_within_same_run_4(
            attempt_id, run
        )
        with self.assertRaises(ValueError):
            registration.record_submission_fact(
                attempt_id,
                submission_id="new-resend",
                kind="resume_login",
                stage="otp_resend",
                phase="dispatch_intent",
                endpoint_kind="otp_resend",
                run_id=int(run["id"]),
                execution_id="resume-resend-execution",
            )

    def test_existing_queued_job_run_is_started_by_worker(self):
        job_id = self._job("queued-run@example.test")
        attempt = registration.ensure_attempt_for_job(job_id)
        queued = registration.start_run(int(attempt["id"]), job_id=job_id)

        running = registration.start_run(
            int(attempt["id"]),
            job_id=job_id,
            initial_status="running",
            started_at="2026-08-28T12:00:00+08:00",
            execution_id="worker-execution",
            worker_pid=123,
        )

        self.assertEqual(running["id"], queued["id"])
        self.assertEqual(running["status"], "running")
        self.assertIsNotNone(running["started_at"])
        self.assertEqual(running["execution_id"], "worker-execution")

    def test_unknown_request_does_not_rewind_and_manual_reconcile_is_terminal(self):
        attempt = registration.create_attempt("unknown@example.test")
        attempt_id = int(attempt["id"])
        with self.assertRaises(ValueError):
            registration.mark_request_unknown(attempt_id, target="account")
        registration.advance_checkpoint(attempt_id, "account_request_started")
        unknown = registration.mark_request_unknown(attempt_id, target="account")
        self.assertEqual(unknown["checkpoint"], "account_request_started")
        self.assertEqual(unknown["remote_account_state"], "request_unknown")
        reconciled = registration.mark_manual_reconcile(attempt_id)
        self.assertEqual(reconciled["checkpoint"], "manual_reconcile")
        self.assertEqual(reconciled["target_status"], "manual_reconcile")

    def test_confirmed_register_response_stays_confirmed_when_later_result_is_unknown(self):
        attempt = registration.create_attempt("confirmed-response@example.test")
        attempt_id = int(attempt["id"])
        registration.advance_checkpoint(attempt_id, "password_confirmed", remote_identity_state="confirmed")
        unknown = registration.mark_request_unknown(
            attempt_id,
            target="identity",
            identity_response_confirmed=True,
            detail={"cause_code": "email_otp_no_mail"},
        )
        self.assertEqual("confirmed", unknown["remote_identity_state"])
        self.assertEqual("request_unknown", unknown["remote_account_state"])
        self.assertEqual("request_unknown", unknown["target_status"])
        self.assertEqual("password_confirmed", unknown["checkpoint"])

    def test_startup_recovery_only_changes_active_registration_runs(self):
        attempt = registration.create_attempt("recovery@example.test")
        run = registration.start_run(int(attempt["id"]), execution_id="worker-1")
        self.assertEqual(registration.recover_interrupted_runs(), 1)
        self.assertEqual(registration.get_run(int(run["id"]))["status"], "interrupted")
        self.assertEqual(registration.recover_interrupted_runs(), 0)

    def test_terminal_run_only_clears_its_own_active_execution(self):
        attempt = registration.create_attempt("terminal-run@example.test")
        attempt_id = int(attempt["id"])
        first = registration.start_run(attempt_id, execution_id="worker-old")
        registration.advance_checkpoint(
            attempt_id,
            "email_claimed",
            run_id=int(first["id"]),
            execution_id="worker-old",
        )
        self.assertEqual("worker-old", registration.get_attempt(attempt_id)["active_execution_id"])

        registration.finish_run(int(first["id"]), status="failed")
        self.assertIsNone(registration.get_attempt(attempt_id)["active_execution_id"])

        second = registration.retry_run(attempt_id, execution_id="worker-new")
        registration.advance_checkpoint(
            attempt_id,
            "auth_started",
            run_id=int(second["id"]),
            execution_id="worker-new",
        )
        registration.finish_run(int(first["id"]), status="failed")
        self.assertEqual("worker-new", registration.get_attempt(attempt_id)["active_execution_id"])

    def test_token_persists_core_account_immediately_and_repeated_call_is_idempotent(self):
        attempt = registration.create_attempt("token@example.test")
        result = registration.persist_core_account(
            int(attempt["id"]),
            access_token="at-1",
            account={"plan_type": "free"},
        )
        self.assertEqual(result["account"]["email"], "token@example.test")
        self.assertEqual(result["account"]["access_token"], "at-1")
        again = registration.persist_core_account(
            int(attempt["id"]),
            access_token="at-2",
            account={"plan_type": "plus"},
        )
        self.assertEqual(int(result["account_id"]), int(again["account_id"]))
        self.assertEqual(account_record_access.account_count(), 1)
        self.assertEqual(registration.get_attempt(int(attempt["id"]))["local_account_state"], "persisted")

    def test_core_registration_inherits_invalid_mailbox_and_token_update_keeps_marker(self):
        email = "invalid-core@icloud.test"
        team_registration_records.create_icloud_mailbox(
            {
                "email": email,
                "account_id": "invalid-apple",
                "status": "used",
            }
        )
        db.set_accounts_email_invalid(invalid=True, icloud_account_id="invalid-apple", reason="副号失效")
        attempt = registration.create_attempt(email)

        result = registration.persist_core_account(
            int(attempt["id"]),
            access_token="synthetic-first",
            account={"email_source": "icloud_hide"},
        )

        self.assertIs(result["account"]["email_invalid"], True)
        self.assertEqual(result["account"]["email_invalid_reason"], "副号失效")
        again = registration.persist_core_account(
            int(attempt["id"]),
            access_token="synthetic-next",
            account={"email_invalid": False, "email_invalid_reason": "旧快照"},
        )
        self.assertIs(again["account"]["email_invalid"], True)
        self.assertEqual(again["account"]["email_invalid_reason"], "副号失效")

    def test_confirmed_password_checkpoint_inherits_invalid_mailbox(self):
        email = "invalid-checkpoint@icloud.test"
        team_registration_records.create_icloud_mailbox(
            {
                "email": email,
                "account_id": "invalid-apple",
                "status": "used",
            }
        )
        db.set_accounts_email_invalid(invalid=True, icloud_account_id="invalid-apple", reason="副号失效")
        attempt = registration.create_attempt(email)
        run = registration.start_run(int(attempt["id"]), execution_id="invalid-mailbox-run", initial_status="running")

        result = registration.save_password_checkpoint(
            int(attempt["id"]),
            email=email,
            password="SyntheticPassword!",
            state="confirmed",
            run_id=int(run["id"]),
            execution_id="invalid-mailbox-run",
            account={"email_source": "icloud_hide", "email_invalid": False},
        )

        saved = team_registration_records.snapshot_account(int(result["account_id"]))
        self.assertIs(saved["email_invalid"], True)
        self.assertEqual(saved["email_invalid_reason"], "副号失效")

    def test_core_registration_keeps_existing_case_insensitive_mailbox_marker(self):
        existing_id = db.insert_account(email="MixedCase@icloud.test", access_token="synthetic-old")
        db.set_accounts_email_invalid([existing_id], invalid=True, reason="邮箱失效")
        attempt = registration.create_attempt("mixedcase@icloud.test")

        result = registration.persist_core_account(int(attempt["id"]), access_token="synthetic-next")

        self.assertEqual(result["account_id"], existing_id)
        self.assertIs(result["account"]["email_invalid"], True)
        self.assertEqual(account_record_access.account_count(), 1)
