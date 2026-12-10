"""销售诊断使用规范目录和实际动作词汇。"""
from unittest import TestCase

from core.operations.diagnostics.catalog import DIAGNOSTIC_COMPONENTS, DIAGNOSTIC_OPERATIONS, get_reason, label_catalog


class CommerceDiagnosticCatalogTests(TestCase):

    def test_known_sales_reasons_keep_legacy_codes_and_specific_categories(self):
        self.assertEqual("transport", get_reason("shop_timeout").category)
        self.assertEqual("local_runtime", get_reason("listing_encryption_unavailable").category)
        self.assertEqual("workflow", get_reason("source_archive_unconfirmed").category)

    def test_registered_commerce_actions_can_identify_sales_and_readback(self):
        self.assertIn("sales_inventory_readback", DIAGNOSTIC_OPERATIONS)
        self.assertIn("sales_shop", DIAGNOSTIC_COMPONENTS)
        self.assertIn("sales_source", DIAGNOSTIC_COMPONENTS)
