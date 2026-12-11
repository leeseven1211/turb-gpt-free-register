# -*- coding: utf-8 -*-
import unittest

from core.operations.errors import classify_task_error


class MailboxFailureClassificationTests(unittest.TestCase):
    def test_local_butler_inventory_empty_is_not_unclassified(self):
        info = classify_task_error(
            "RuntimeError: 所选邮箱来源 email_butler 领取失败: local_email_inventory_empty: 本地 Butler 邮箱库存为空，请先手动导入",
            task_type="registration", stage="email", error_code="unknown.unclassified",
        )
        self.assertEqual("local_email_inventory_empty", info["code"])
        self.assertEqual("本地 Butler 邮箱库存为空", info["summary"])
        self.assertEqual("internal", info["source"])

    def test_butler_cutover_and_report_failures_are_classified(self):
        for code in ("email_cutover_target_invalid", "email_cutover_route_changed", "icloud_result_conflict", "icloud_identity_not_found"):
            with self.subTest(code=code):
                info = classify_task_error(f"Butler 操作失败: {code}")
                self.assertEqual(info["code"], code)
                self.assertNotEqual(info["display_code"], "UNK-000")

    def test_butler_recipient_failures_have_specific_causes_for_raw_and_structured_errors(self):
        codes = ("recipient_contract_unsupported", "recipient_evidence_missing", "recipient_ambiguous",
                 "recipient_mismatch", "mailbox_mismatch", "inbound_code_timeout")
        for code in codes:
            for raw, structured in [(f"Email Butler 严格收件取码失败: {code}: 取码失败", ""), ("收件失败", code)]:
                with self.subTest(code=code, structured=bool(structured)):
                    info = classify_task_error(raw, task_type="registration", error_code=structured)
                    self.assertEqual(info["code"], code)
                    self.assertTrue(info["display_code"].startswith("MAIL-RECIPIENT-"))
                    self.assertNotEqual(info["retryability"], "not_retryable")

    def test_butler_source_failures_are_classified_and_allow_conditional_retry(self):
        for code in ("source_untrusted", "source_authentication_failed"):
            for raw, structured in [(f"Email Butler 入站取码失败: {code}", ""), ("来源核验失败", code)]:
                with self.subTest(code=code, structured=bool(structured)):
                    info = classify_task_error(raw, task_type="registration", error_code=structured)
                    self.assertEqual(info["code"], code)
                    self.assertTrue(info["display_code"].startswith("MAIL-"))
                    self.assertEqual(info["retryability"], "conditional")

    def test_unsupported_mailbox_scan_connector_has_specific_retryable_cause(self):
        info = classify_task_error("原收件配置不支持扫描", task_type="deactivation_mail",
            error_code="email_scan_connector_unsupported")
        self.assertEqual(info["code"], "email_scan_connector_unsupported")
        self.assertEqual(info["display_code"], "MAIL-SCAN-001")
        self.assertEqual(info["retryability"], "conditional")

    def test_subaddress_inventory_shortage_is_specific_and_retryable(self):
        for task_type in ('registration', 'email_change'):
            info = classify_task_error(
                '所选邮箱领取失败: email_derivation_inventory_empty: 子地址库存不足，请先生成子邮箱',
                task_type=task_type, error_code='unknown.unclassified')
            self.assertEqual(info['code'], 'email_derivation_inventory_empty')
            self.assertEqual(info['display_code'], 'MAIL-STOCK-001')
            self.assertEqual(info['retryability'], 'retryable')
            self.assertEqual(info['next_action'], 'generate_email_inventory')

    def test_subaddress_structured_causes_are_all_classified(self):
        for code in ('email_derivation_inventory_empty', 'email_derivation_identity_conflict',
                     'email_derivation_source_unsupported', 'email_derivation_profile_unavailable',
                     'email_derivation_capacity_exhausted', 'email_derivation_request_conflict',
                     'email_derivation_source_disabled', 'email_derivation_parent_unavailable',
                     'email_derivation_address_invalid', 'email_derivation_address_collision'):
            with self.subTest(code=code):
                info = classify_task_error('子地址操作失败', error_code=code)
                self.assertEqual(info['code'], code)
                self.assertNotEqual(info['display_code'], 'UNK-000')

    def test_short_lived_mailbox_errors_do_not_offer_verification_resume(self):
        for code in ('email_resource_expired', 'email_resource_expiry_invalid', 'email_resource_read_failed'):
            with self.subTest(code=code):
                info = classify_task_error('邮箱读取失败', stage='email_verification',
                                           task_type='registration', error_code=code)
                self.assertEqual(info['code'], code)
                self.assertTrue(info['display_code'].startswith('MAIL-RESOURCE-'))
                self.assertNotEqual(info['next_action'], 'resume_email_verification')

    def test_invalid_mailbox_keeps_specific_cause_in_registration_and_account_tasks(self):
        from core.operations.diagnostics import get_reason
        from core.registration.service import _registration_request_unknown_facts

        diagnostics = {"operation": "mailbox_wait", "failure_kind": "mailbox_error",
                       "mailbox_error_code": "email_resource_invalid", "otp_received": False,
                       "exception_type": "GenericApiMailError"}
        facts = _registration_request_unknown_facts({
            "cause_code": "email_resource_invalid", "outcome": "request_unknown",
            "registration_diagnostics": diagnostics,
        })
        self.assertEqual("email_resource_invalid", facts.get("cause_code"))
        self.assertEqual(diagnostics, facts.get("registration_diagnostics"))
        for task_type in ("registration", "registration_resume", "token_refresh", "password_setup"):
            with self.subTest(task_type=task_type):
                info = classify_task_error("邮箱读取失败", stage="email_verification", task_type=task_type,
                                           error_code="email_resource_invalid")
                self.assertEqual("email_resource_invalid", info["code"])
                self.assertEqual("MAIL-RESOURCE-004", info["display_code"])
                self.assertEqual("邮箱失效：邮箱不存在或已撤销", info["summary"])
                self.assertEqual("inspect_email_resource", info["next_action"])
                self.assertEqual("conditional", info["retryability"])
        self.assertEqual("resource", get_reason("email_resource_invalid").category)

    def test_remail_inventory_shortage_is_displayed_before_coarse_http_failure(self):
        for task_type, message in (
            ("registration", "RuntimeError: 所选邮箱来源 remail 领取失败: Remail 库存不足 (HTTP 422)"),
            ("registration", "registration_failed: RuntimeError: Remail 库存不足 (HTTP 422)"),
            ("email_change", "邮箱换绑失败: Remail 库存不足 (HTTP 422)"),
        ):
            with self.subTest(task_type=task_type, message=message):
                info = classify_task_error(message, task_type=task_type, error_code="unknown.unclassified")
                self.assertEqual(info["code"], "external.email")
                self.assertEqual(info["summary"], "库存不足")

    def test_imap_otp_timeout_is_email_service_error(self):
        info = classify_task_error("Gmail IMAP 等待验证码超时；尚未收到新的 OpenAI 验证码邮件")
        self.assertEqual(info["code"], "external.email")


if __name__ == "__main__":
    unittest.main()
