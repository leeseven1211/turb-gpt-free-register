import re
import unittest

from core.operations.diagnostics import catalog, get_reason
from core.operations.diagnostics.catalog import DIAGNOSTIC_ADAPTERS, REASONS, UNMAPPED_LEGACY_REASON_CODES, label_catalog
from core.operations.error_labels import CAUSE_CODE_LABELS, CODE_LABELS


class DiagnosticCatalogTests(unittest.TestCase):
    def test_known_reason_has_stable_category_and_label(self):
        reason = get_reason("internal.storage")
        self.assertEqual(reason.category, "local_runtime")
        self.assertEqual(reason.short_label, "数据存储异常")
        self.assertEqual(reason.specificity, "identified")

    def test_distinguishes_coarse_control_and_diagnostic_gap(self):
        for code, category, specificity in (
            ("external.openai", "remote_service", "coarse"),
            ("account_action_request_unknown", "diagnostics", "coarse"),
            ("service.interrupted", "control", "identified"),
            ("task_failure_diagnostics_missing", "diagnostics", "missing"),
            ("diagnostic_evidence_conflict", "diagnostics", "conflict"),
        ):
            reason = get_reason(code)
            self.assertEqual((reason.category, reason.specificity), (category, specificity))

    def test_unknown_code_is_preserved_without_keyword_classification(self):
        reason = get_reason("new_database_timeout_429")
        self.assertEqual(reason.reason_code, "new_database_timeout_429")
        self.assertEqual((reason.category, reason.specificity), ("diagnostics", "missing"))
        self.assertEqual(reason.short_label, "失败诊断缺失")

    def test_legacy_inventory_accounts_for_registered_and_outstanding_codes(self):
        existing = CODE_LABELS.keys() | CAUSE_CODE_LABELS.keys()
        migrated = REASONS.keys() & existing
        self.assertTrue(CODE_LABELS.keys() <= migrated)
        self.assertTrue(migrated.isdisjoint(UNMAPPED_LEGACY_REASON_CODES))
        self.assertEqual(existing, migrated | UNMAPPED_LEGACY_REASON_CODES)
        for missing_code in UNMAPPED_LEGACY_REASON_CODES:
            reason = get_reason(missing_code)
            self.assertEqual((reason.reason_code, reason.category, reason.specificity),
                             (missing_code, "diagnostics", "missing"))

    def test_mfa_transport_and_http_rate_limit_keep_their_action(self):
        timeout = get_reason("mfa_verify_transport_timeout")
        rate_limit = get_reason("OA-MFA-429")
        self.assertEqual((timeout.category, timeout.short_label), ("transport", "双重验证请求超时"))
        self.assertEqual((rate_limit.category, rate_limit.short_label), ("remote_service", "双重验证请求受限流"))
        self.assertEqual(rate_limit.reason_code, "mfa_verify_http_rate_limited")
        self.assertEqual(timeout.allowed_operations, ("mfa_verify",))
        self.assertEqual(rate_limit.allowed_operations, ("mfa_verify",))
        self.assertIs(get_reason("NET-MFA-001"), timeout)
        self.assertNotIn("NET-MFA-001", REASONS)

    def test_plan_rate_limit_display_alias_uses_existing_reason(self):
        reason = get_reason("OA-PLAN-429")
        self.assertEqual(reason.reason_code, "plan_http_rate_limited")
        self.assertEqual(reason.short_label, "套餐请求受限流")

    def test_legacy_http_inventory_tracks_unmigrated_statuses_for_known_families(self):
        outstanding = catalog.UNMAPPED_LEGACY_HTTP_DISPLAY_CODES
        for code in ("OA-MFA-401", "OA-MFA-403", "OA-MFA-503",
                     "MAIL-OTP-HTTP-418", "OA-REG-429", "OA-AUTH-403", "OA-EXTRACT-502", "LINK-HTTP-400"):
            self.assertIn(code, outstanding)
            reason = get_reason(code)
            self.assertEqual((reason.reason_code, reason.category, reason.specificity),
                             (code, "diagnostics", "missing"))
        for code in ("OA-MFA-429", "OA-PLAN-429", "OA-MFA-200", "OA-MFA-600", "NET-OTHER-503"):
            self.assertNotIn(code, outstanding)

    def test_twofa_pending_is_account_state_with_check_operation(self):
        reason = get_reason("twofa_prior_activation_unconfirmed")
        self.assertEqual((reason.category, reason.specificity), ("account_state", "identified"))
        self.assertEqual(reason.allowed_operations, ("twofa_candidate_check",))

    def test_provider_codes_require_provider_scope(self):
        reason = get_reason("LINK_EXPIRED", provider="xxsyun")
        self.assertEqual(reason.reason_code, "xxsyun_payment_link_expired")
        for provider in (None, "lumen_flow", "legacy"):
            unknown = get_reason("LINK_EXPIRED", provider=provider)
            self.assertEqual((unknown.reason_code, unknown.category), ("LINK_EXPIRED", "diagnostics"))

    def test_frontend_labels_are_generated_from_unique_reason_definitions(self):
        labels = label_catalog()
        self.assertEqual(labels["version"], 1)
        self.assertEqual(set(labels["reasonLabels"]), set(REASONS))
        self.assertEqual(labels["aliases"]["OA-MFA-429"], "mfa_verify_http_rate_limited")
        self.assertEqual(labels["reasonLabels"]["internal.storage"], "数据存储异常")
        self.assertEqual(labels["categoryLabels"]["control"], "控制原因")
        self.assertEqual(set(REASONS), {reason.reason_code for reason in REASONS.values()})
        for reason in REASONS.values():
            self.assertRegex(reason.short_label, re.compile(r"[\u3400-\u9fff]"))
            self.assertLessEqual(len(reason.short_label), labels["maxLength"])

    def test_adapter_entries_are_diagnostic_callables(self):
        self.assertTrue(all(callable(adapter) for adapter in DIAGNOSTIC_ADAPTERS.values()))
