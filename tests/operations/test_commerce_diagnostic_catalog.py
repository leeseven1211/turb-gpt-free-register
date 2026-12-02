"""支付与销售诊断使用规范目录和实际动作词汇。"""
from unittest import TestCase

from core.operations.diagnostics.catalog import DIAGNOSTIC_COMPONENTS, DIAGNOSTIC_OPERATIONS, get_reason, label_catalog
from core.operations.stages import flow_for


class CommerceDiagnosticCatalogTests(TestCase):
    def test_xxsyun_business_codes_are_identified_and_provider_scoped(self):
        for code, canonical in (
            ("MATERIAL_UNSUPPORTED", "xxsyun_payment_material_unsupported"),
            ("INVALID_AT", "xxsyun_payment_invalid_at"),
            ("LINK_EXPIRED", "xxsyun_payment_link_expired"),
        ):
            with self.subTest(code=code):
                reason = get_reason(code, provider="xxsyun")
                self.assertEqual((canonical, "identified"), (reason.reason_code, reason.specificity))
                self.assertEqual("missing", get_reason(code, provider="anguang").specificity)
                self.assertEqual(reason.short_label, label_catalog()["reasonLabels"][canonical])

    def test_known_sales_reasons_keep_legacy_codes_and_specific_categories(self):
        self.assertEqual("transport", get_reason("shop_timeout").category)
        self.assertEqual("local_runtime", get_reason("listing_encryption_unavailable").category)
        self.assertEqual("workflow", get_reason("source_archive_unconfirmed").category)

    def test_registered_commerce_actions_can_identify_payment_and_readback(self):
        self.assertIn("independent_payment_submit", DIAGNOSTIC_OPERATIONS)
        self.assertIn("sales_inventory_readback", DIAGNOSTIC_OPERATIONS)
        self.assertIn("anguang", DIAGNOSTIC_COMPONENTS)
        self.assertIn("huanguang", DIAGNOSTIC_COMPONENTS)

    def test_extract_template_includes_observed_payment_and_verification_stages(self):
        run = {"data": {"mode": "auto_payment", "workbench_action": "sync_status"},
               "result_summary": {"plus_status": "pending", "aftercare_status": "failed"}}
        steps = {step["id"] for step in flow_for("extract_link", run)}
        self.assertTrue({"remote_sync", "payment", "plus", "aftercare"} <= steps)
        legacy = {step["id"] for step in flow_for("extract_link")}
        self.assertTrue({"remote_sync", "payment", "plus", "aftercare"}.isdisjoint(legacy))
        extract_only = {step["id"] for step in flow_for("extract_link", {"data": {"mode": "extract_only"}})}
        self.assertNotIn("payment", extract_only)
