"""RegistrationDiagnosticCorrectionTests 的分组测试；原测试类保留收集身份和生命周期。"""

from __future__ import annotations
from unittest.mock import patch
from tests.storage_support import registration_diagnostic_correction_scenario
from tests.storage_support import registration_diagnostic_correction_database_facts1


class RegistrationDiagnosticCorrectionTestsCases2:
    def test_existing_received_code_evidence_prevents_timeout_correction(self):
        ids = self._fixture()
        registration_diagnostic_correction_scenario.existing_received_code_evidence_prevents_timeout_correction_database_2(
            ids
        )
        before = self._snapshot(*ids)
        with self.assertRaises(ValueError):
            self._correct(ids[2])
        self.assertEqual(before, self._snapshot(*ids))

    def test_new_diagnostic_cannot_claim_no_mail_after_a_code_or_http_response(self):
        ids = self._fixture()
        before = self._snapshot(*ids)
        for extra in (
            {"otp_received": True},
            {"profile_confirmed": True},
            {"http_status": 401},
            {"last_confirmed_stage": "email_otp"},
        ):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                self._correct(ids[2], diagnostics={**self.diagnostics, **extra})
        self.assertEqual(before, self._snapshot(*ids))

    def test_plain_failed_run_keeps_its_error_prefix_and_sanitizes_extra_fields(self):
        ids = self._fixture(status="failed")
        registration_diagnostic_correction_scenario.plain_failed_run_keeps_its_error_prefix_and_sanitizes_extra_fields_database_2(
            ids
        )
        updated = self._correct(ids[2], diagnostics={**self.diagnostics, "raw_response": "不得保存的正文"})
        self.assertEqual("email_otp_no_mail: 等待窗口内未收到验证码邮件", updated["error_message"])
        self.assertEqual("failed", updated["status"])
        self.assertNotIn("raw_response", updated["result_summary"]["registration_diagnostics"])

    def test_formal_correction_refreshes_saved_snapshot_and_audits_in_same_transaction(self):
        from core.storage.operations import store
        from core.operations.diagnostics.adapters.registration import registration_observation

        from core import account_task_store

        self.enterContext(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(account_task_store, "_READY_KEY", ""))
        account_task_store.init()
        ids = self._fixture()
        self.assertTrue(
            store.refresh_registration_diagnostic(
                ids[0],
                diagnostic=registration_observation(None, status="failed"),
            )["updated"]
        )
        before = self._snapshot(*ids)["operation_run"]
        self._correct(ids[2])
        after = self._snapshot(*ids)["operation_run"]
        self.assertEqual("email_otp_no_mail", after["diagnostic"]["primary"]["reason_code"])
        self.assertEqual(2, after["diagnostic_revision"])
        audit = registration_diagnostic_correction_database_facts1.formal_correction_refreshes_saved_snapshot_and_audits_in_same_transaction_facts_2(
            after
        )
        self.assertEqual(before["diagnostic"], audit["before_diagnostic"])
        self.assertEqual(after["diagnostic"], audit["after_diagnostic"])
