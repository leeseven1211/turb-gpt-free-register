"""按场景拆分的回归用例；由原测试类组合并收集。"""

from __future__ import annotations
import json
import unittest
from core import db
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


class RegistrationFactsTestsCases1:
    def test_job_links_one_attempt_and_retries_add_runs(self):
        job_id = self._job()
        attempt = registration.ensure_attempt_for_job(job_id)
        self.assertEqual(attempt["checkpoint"], "created")
        linked = team_registration_records.snapshot_registration_job(job_id)
        self.assertEqual(int(linked["attempt_id"]), int(attempt["id"]))

        first = registration.start_run(int(attempt["id"]), job_id=job_id)
        registration.finish_run(int(first["id"]), status="failed", error_code="network_timeout")
        second = registration.retry_run(int(attempt["id"]), action_type="registration_resume")
        self.assertNotEqual(int(first["id"]), int(second["id"]))
        self.assertEqual(len(registration.list_runs(int(attempt["id"]))), 2)
        self.assertEqual(len({int(item["attempt_id"]) for item in registration.list_runs(int(attempt["id"]))}), 1)

    def test_legacy_create_job_writes_attempt_and_first_run(self):
        job = db.create_job("outlook")
        self.assertIsNotNone(job.get("attempt_id"))
        runs = registration.list_runs(int(job["attempt_id"]))
        self.assertEqual(len(runs), 1)
        self.assertEqual(int(runs[0]["job_id"]), int(job["id"]))

    def test_refreshed_otp_supersedes_original_fact_before_same_run_retry(self):
        from types import SimpleNamespace

        attempt = registration.create_attempt("otp-refresh@example.test")
        run = registration.start_run(int(attempt["id"]), execution_id="otp-refresh", initial_status="running")
        driver = SimpleNamespace(
            _registration_fact_context={
                "attempt_id": int(attempt["id"]),
                "run_id": int(run["id"]),
                "execution_id": "otp-refresh",
            }
        )
        original = BrowserSubmissionReceipt(kind="otp", stage="email_otp", endpoint_kind="otp_submit")
        retry = BrowserSubmissionReceipt(kind="otp", stage="email_otp", endpoint_kind="otp_submit")
        record_browser_submission_fact(driver, "dispatch_intent", receipt=original)
        record_browser_submission_fact(driver, "unknown", receipt=original, result="unknown")
        with self.assertRaisesRegex(ValueError, "未决浏览器"):
            record_browser_submission_fact(driver, "dispatch_intent", receipt=retry)
        record_browser_submission_fact(
            driver,
            "superseded",
            receipt=original,
            result="unknown",
            error_type="otp_refresh_retry",
        )
        record_browser_submission_fact(driver, "dispatch_intent", receipt=retry)
        record_browser_submission_fact(driver, "unknown", receipt=retry, result="unknown")
        resend = BrowserSubmissionReceipt(kind="otp_resend", stage="otp_resend", endpoint_kind="otp_resend")
        with self.assertRaisesRegex(ValueError, "未决浏览器"):
            record_browser_submission_fact(driver, "dispatch_intent", receipt=resend)
        record_browser_submission_fact(driver, "rejected", receipt=retry, result="failure")
        record_browser_submission_fact(driver, "dispatch_intent", receipt=resend)
        private = registration.get_private_resume_context(int(attempt["id"]), email="otp-refresh@example.test")
        facts = private["submission_facts"]
        self.assertTrue(any(x["submission_id"] == original.submission_id and x["phase"] == "unknown" for x in facts))
        self.assertTrue(
            any(
                x["submission_id"] == original.submission_id and x["phase"] == "superseded" and x["result"] == "unknown"
                for x in facts
            )
        )
        self.assertEqual(unresolved_submission_ids(facts), {resend.submission_id})

    def test_superseding_is_limited_to_explicit_otp_refresh_retry(self):
        for kind, stage, endpoint, marker in (
            ("password", "password_create", "password_submit", "otp_refresh_retry"),
            ("otp", "email_otp", "otp_submit", ""),
            ("otp_resend", "otp_resend", "otp_resend", "otp_refresh_retry"),
        ):
            with self.subTest(kind=kind, marker=marker):
                receipt = BrowserSubmissionReceipt(kind=kind, stage=stage, endpoint_kind=endpoint)
                with self.assertRaisesRegex(ValueError, "只有验证码刷新后补交"):
                    receipt.safe_fact(phase="superseded", result="unknown", error_type=marker)

    def test_attempt_checkpoint_stays_monotonic_while_run_event_can_resume_earlier_stage(self):
        attempt = registration.create_attempt("checkpoint@example.test")
        attempt_id = int(attempt["id"])
        registration.advance_checkpoint(attempt_id, "email_claimed", event_uuid="event-1")
        registration.advance_checkpoint(attempt_id, "auth_started", event_uuid="event-2")
        preserved = registration.advance_checkpoint(attempt_id, "created", event_uuid="event-3")
        self.assertEqual(preserved["checkpoint"], "auth_started")
        registration.advance_checkpoint(attempt_id, "auth_started", event_uuid="event-2")
        events = registration.events(attempt_id)
        self.assertEqual(len(events), 3)
        resumed = next(item for item in events if item["event_uuid"] == "event-3")
        self.assertEqual(resumed["detail"]["attempt_checkpoint_preserved"], "auth_started")
        self.assertEqual(resumed["detail"]["run_checkpoint"], "created")

    def test_submission_fence_preserves_unresolved_fact_beyond_history_window(self):
        attempt = registration.create_attempt("submission-fence@example.test")
        attempt_id = int(attempt["id"])
        run = registration.start_run(
            attempt_id,
            execution_id="submission-fence-execution",
            initial_status="running",
        )
        run_id = int(run["id"])
        historical = [
            {
                "submission_id": "old-unknown",
                "kind": "email",
                "stage": "submit_email",
                "phase": "dispatch_intent",
                "endpoint_kind": "email_submit",
            }
        ]
        historical.extend(
            {
                "submission_id": f"closed-{index}",
                "kind": "email",
                "stage": "submit_email",
                "phase": "confirmed",
                "endpoint_kind": "email_submit",
            }
            for index in range(140)
        )
        registration_storage_dbfacts1.facts_submission_fence_preserves_unresolved_fact_beyond_history_window_1(
            attempt_id, historical
        )

        registration.record_submission_fact(
            attempt_id,
            submission_id="old-unknown",
            kind="email",
            stage="submit_email",
            phase="unknown",
            endpoint_kind="email_submit",
            result="unknown",
            run_id=run_id,
            execution_id="submission-fence-execution",
        )
        private = registration.get_private_resume_context(
            attempt_id,
            email="submission-fence@example.test",
        )
        facts = private.get("submission_facts") or []
        self.assertIn("old-unknown", unresolved_submission_ids(facts))

        registration.record_submission_fact(
            attempt_id,
            submission_id="old-unknown",
            kind="email",
            stage="submit_email",
            phase="confirmed",
            endpoint_kind="email_submit",
            result="success",
            run_id=run_id,
            execution_id="submission-fence-execution",
        )
        registration.record_submission_fact(
            attempt_id,
            submission_id="old-unknown",
            kind="email",
            stage="submit_email",
            phase="request_observed",
            endpoint_kind="email_submit",
            run_id=run_id,
            execution_id="submission-fence-execution",
        )
        loaded = registration.get_attempt(attempt_id)
        self.assertEqual("confirmed", (loaded.get("data") or {}).get("last_submission_phase"))

    def test_browser_submission_helper_persists_before_advancing_receipt_phase(self):
        attempt = registration.create_attempt("receipt-helper@example.test")
        attempt_id = int(attempt["id"])
        run = registration.start_run(
            attempt_id,
            execution_id="receipt-helper-execution",
            initial_status="running",
        )
        driver = type("Driver", (), {})()
        driver._registration_fact_context = {
            "attempt_id": attempt_id,
            "run_id": int(run["id"]),
            "execution_id": "receipt-helper-execution",
            "job_id": None,
        }
        receipt = BrowserSubmissionReceipt(
            kind="otp",
            stage="email_otp",
            endpoint_kind="otp_submit",
            http_method="POST",
        )
        driver._browser_submission_receipt = receipt
        record_browser_submission_fact(driver, "prepared", receipt=receipt)
        record_browser_submission_fact(driver, "dispatch_intent", receipt=receipt)
        self.assertEqual(receipt.phase, "dispatch_intent")
        record_browser_submission_fact(driver, "confirmed", receipt=receipt, result="success")
        record_browser_submission_fact(driver, "request_observed", receipt=receipt)
        self.assertEqual(receipt.phase, "confirmed")
        private = registration.get_private_resume_context(
            attempt_id,
            email="receipt-helper@example.test",
        )
        phases = [
            item["phase"]
            for item in private.get("submission_facts", [])
            if item.get("submission_id") == receipt.submission_id
        ]
        self.assertIn("dispatch_intent", phases)
        self.assertIn("confirmed", phases)

    def test_explicit_resume_login_can_create_new_email_submission_after_unknown(self):
        attempt = registration.create_attempt("resume-login@example.test")
        attempt_id = int(attempt["id"])
        run = registration.start_run(
            attempt_id,
            execution_id="resume-login-execution",
            initial_status="running",
            action_type="registration_resume",
        )
        run_id = int(run["id"])
        registration.save_password_checkpoint(
            attempt_id,
            email="resume-login@example.test",
            password="SavedPass123!",
            state="started",
            run_id=run_id,
            execution_id="resume-login-execution",
        )
        registration_storage_dbfacts1.facts_explicit_resume_login_can_create_new_email_submission_after_unknown_2(
            attempt_id
        )

        registration.record_submission_fact(
            attempt_id,
            submission_id="resume-new",
            kind="resume_login",
            stage="submit_email",
            phase="dispatch_intent",
            endpoint_kind="email_submit",
            http_method="POST",
            run_id=run_id,
            execution_id="resume-login-execution",
        )
        for submission_id, stage, endpoint_kind in (
            ("resume-new", "submit_email", "email_submit"),
            ("resume-password", "login_password", "password_submit"),
            ("resume-otp", "email_otp", "otp_submit"),
        ):
            registration.record_submission_fact(
                attempt_id,
                submission_id=submission_id,
                kind="resume_login",
                stage=stage,
                phase="confirmed" if submission_id == "resume-new" else "dispatch_intent",
                endpoint_kind=endpoint_kind,
                http_method="POST",
                run_id=run_id,
                execution_id="resume-login-execution",
            )
            if submission_id != "resume-new":
                registration.record_submission_fact(
                    attempt_id,
                    submission_id=submission_id,
                    kind="resume_login",
                    stage=stage,
                    phase="confirmed",
                    endpoint_kind=endpoint_kind,
                    http_method="POST",
                    result="success",
                    run_id=run_id,
                    execution_id="resume-login-execution",
                )
        private = registration.get_private_resume_context(
            attempt_id,
            email="resume-login@example.test",
        )
        self.assertIn(
            "resume-new",
            {item.get("submission_id") for item in private.get("submission_facts") or []},
        )
        self.assertEqual(
            {"old"},
            unresolved_submission_ids(private.get("submission_facts") or []),
        )
