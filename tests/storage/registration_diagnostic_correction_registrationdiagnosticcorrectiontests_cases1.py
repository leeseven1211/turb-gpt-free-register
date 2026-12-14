"""RegistrationDiagnosticCorrectionTests 的分组测试；原测试类保留收集身份和生命周期。"""

from __future__ import annotations
from tests.storage_support import storage_regression_hooks as hooks
from copy import deepcopy
from unittest.mock import patch
from core.storage.operations import store as operation_store
from tests.storage_support import record_fixtures
from tests.storage_support import registration_diagnostic_correction_scenario
from tests.storage_support import registration_diagnostic_correction_database_facts1


class RegistrationDiagnosticCorrectionTestsCases1:
    def test_correction_preserves_all_execution_and_recovery_facts(self):
        ids = self._fixture()
        before = self._snapshot(*ids)
        updated = self._correct(ids[2])
        after = self._snapshot(*ids)
        self.assertEqual(updated["id"], ids[2])
        expected = deepcopy(before)
        message = "request_unknown: email_otp_no_mail: 等待窗口内未收到验证码邮件"
        expected["run"]["error_message"] = message
        expected["run"]["result_summary"].update(
            cause_code="email_otp_no_mail",
            registration_diagnostics=self.diagnostics,
        )
        expected["job"]["data"]["error_message"] = message
        expected["job"]["data"]["progress_steps"]["email_otp"]["detail"] = message
        self.assertEqual(expected["run"], after["run"])
        self.assertEqual(expected["job"], after["job"])
        self.assertEqual(before["attempt"], after["attempt"])
        self.assertEqual(before["operation_execution"], after["operation_execution"])
        self.assertEqual(before["events"], after["events"][:-1])
        audit = after["events"][-1]
        self.assertEqual("diagnostic.corrected", audit["event_type"])
        self.assertEqual(self.evidence, audit["detail"]["evidence"])
        observed_1 = registration_diagnostic_correction_scenario.correction_preserves_all_execution_and_recovery_facts_database_20(
            ids
        )
        self.assertEqual("email_otp_no_mail", observed_1)

    def test_running_run_is_rejected_without_any_change(self):
        ids = self._fixture(status="running")
        before = self._snapshot(*ids)
        with self.assertRaises(ValueError):
            self._correct(ids[2])
        self.assertEqual(before, self._snapshot(*ids))

    def test_later_account_and_non_diagnostic_projection_facts_are_preserved(self):
        ids = self._fixture()
        record_fixtures.create_account(
            {
                "email": "fixture@example.test",
                "access_token": "fixture-account-token",
                "created_at": "2026-11-04T01:00:00+00:00",
            }
        )
        registration_diagnostic_correction_scenario.later_account_and_non_diagnostic_projection_facts_are_preserved_database_3(
            ids
        )
        before = self._snapshot(*ids)
        self._correct(ids[2])
        after = self._snapshot(*ids)
        for key in ("attempt", "accounts", "operation_events", "operation_execution"):
            self.assertEqual(before[key], after[key], key)
        expected_run = deepcopy(before["operation_run"])
        expected_run["result_summary"].update(
            cause_code="email_otp_no_mail",
            registration_diagnostics=self.diagnostics,
        )
        expected_run["progress_steps"]["email_otp"]["detail"] = after["run"]["error_message"]
        for field in (
            "error_category",
            "error_code",
            "error_message",
            "diagnostic",
            "diagnostic_revision",
            "diagnostic_updated_at",
        ):
            expected_run[field] = after["operation_run"][field]
        self.assertEqual(expected_run, after["operation_run"])
        expected_task = deepcopy(before["operation_task"])
        for field in ("error_category", "error_code", "error_message"):
            expected_task[field] = after["operation_run"][field]
        self.assertEqual(expected_task, after["operation_task"])
        self.assertEqual("email_otp_no_mail", after["operation_run"]["error_code"])

    def test_successful_resume_attempt_times_and_projection_are_preserved(self):
        ids = self._fixture()
        account_id = record_fixtures.create_account(
            {
                "email": "fixture@example.test",
                "access_token": "fixture-account-token",
            }
        )
        resume_job_id = record_fixtures.create_registration_job(
            {
                "job_uuid": "successful-resume",
                "email": "fixture@example.test",
                "job_type": "registration_resume",
                "root_job_id": ids[0],
                "parent_job_id": ids[0],
                "status": "success",
                "account_id": account_id,
                "progress_stage": "complete",
                "completed_at": "2026-11-04T00:39:15+00:00",
                "updated_at": "2026-11-04T00:39:15+00:00",
            }
        )
        from core.operation_task_store import sync_registration_job

        sync_registration_job(resume_job_id)
        successful_run, successful_task = (
            registration_diagnostic_correction_database_facts1.successful_resume_attempt_times_and_projection_are_preserved_facts_1(
                ids, resume_job_id
            )
        )
        before = self._snapshot(*ids)
        self.assertEqual(account_id, before["attempt"]["account_id"])
        self.assertEqual("completed", before["attempt"]["checkpoint"])
        self._correct(ids[2])
        after = self._snapshot(*ids)
        self.assertEqual(before["attempt"], after["attempt"])
        self.assertEqual(before["operation_events"], after["operation_events"])
        actuals = registration_diagnostic_correction_scenario.successful_resume_attempt_times_and_projection_are_preserved_database_14(
            successful_run, successful_task
        )
        for expected, actual in zip((successful_task, successful_run), actuals, strict=True):
            self.assertEqual(expected, actual)

    def test_projection_failure_rolls_back_diagnostic_and_audit_together(self):
        ids = self._fixture()
        before = self._snapshot(*ids)
        fail_after_write = hooks.ProjectionWriteFailure()

        with patch.object(operation_store, "_correct_registration_failure_projection", side_effect=fail_after_write):
            with self.assertRaisesRegex(RuntimeError, "模拟投影"):
                self._correct(ids[2])
        self.assertEqual(before, self._snapshot(*ids))

    def test_historical_correction_does_not_replace_newer_current_task_error(self):
        ids = self._fixture()
        registration_diagnostic_correction_scenario.historical_correction_does_not_replace_newer_current_task_error_database_2(
            ids
        )
        before = self._snapshot(*ids)
        self._correct(ids[2])
        after = self._snapshot(*ids)
        self.assertEqual(before["operation_task"], after["operation_task"])
        self.assertEqual("email_otp_no_mail", after["operation_run"]["error_code"])

    def test_unknown_diagnostic_is_not_enough_to_claim_no_mail(self):
        ids = self._fixture()
        before = self._snapshot(*ids)
        with self.assertRaises(ValueError):
            self._correct(ids[2], diagnostics={**self.diagnostics, "operation": "other", "failure_kind": "unknown"})
        self.assertEqual(before, self._snapshot(*ids))

    def test_evidence_rejects_missing_invalid_or_arbitrary_fields(self):
        ids = self._fixture()
        before = self._snapshot(*ids)
        for evidence in (
            {},
            {**self.evidence, "source": "猜测"},
            {**self.evidence, "wait_seconds": True},
            {**self.evidence, "body": "不得传播的正文"},
        ):
            with self.subTest(evidence=evidence), self.assertRaises(ValueError):
                self._correct(ids[2], evidence=evidence)
        self.assertEqual(before, self._snapshot(*ids))

    def test_specific_existing_cause_is_not_overwritten(self):
        ids = self._fixture(cause="protocol_post_otp_transport_failed")
        before = self._snapshot(*ids)
        with self.assertRaises(ValueError):
            self._correct(ids[2])
        self.assertEqual(before, self._snapshot(*ids))

    def test_successful_linked_job_is_not_rewritten(self):
        ids = self._fixture()
        registration_diagnostic_correction_scenario.successful_linked_job_is_not_rewritten_database_2(ids)
        before = self._snapshot(*ids)
        with self.assertRaises(ValueError):
            self._correct(ids[2])
        self.assertEqual(before, self._snapshot(*ids))
